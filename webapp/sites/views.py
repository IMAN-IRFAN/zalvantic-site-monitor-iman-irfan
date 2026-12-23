from datetime import timedelta

from django.db.models import Avg, Count, Max, OuterRef, Q, Subquery
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from webapp.checks.models import Check, Result

from .models import Site

DAYS = 30


def _percent(up, total):
    return round(100 * up / total, 2) if total else None


def dashboard(request):
    since = timezone.now() - timedelta(days=DAYS)
    uptime_results = Result.objects.filter(
        site_check__check_type=Check.Type.UPTIME, checked_at__gte=since
    )

    # One query: uptime counts and average latency for every site at once.
    stats = {
        row["site_check__site_id"]: row
        for row in uptime_results.values("site_check__site_id").annotate(
            total=Count("id"),
            up=Count("id", filter=Q(status="up")),
            avg_latency=Avg("value", filter=Q(status="up")),
        )
    }

    # One query: the latest SSL result of every SSL check.
    latest = Result.objects.filter(site_check=OuterRef("pk")).order_by("-checked_at")
    ssl_by_site = {
        c.site_id: c.days_left
        for c in Check.objects.filter(check_type=Check.Type.SSL).annotate(
            days_left=Subquery(latest.values("value")[:1])
        )
    }

    rows = []
    for site in Site.objects.filter(is_active=True).order_by("name"):
        s = stats.get(site.id, {})
        days_left = ssl_by_site.get(site.id)
        rows.append(
            {
                "site": site,
                "uptime": _percent(s.get("up", 0), s.get("total", 0)),
                "latency": round(s["avg_latency"]) if s.get("avg_latency") is not None else None,
                "ssl_days": int(days_left) if days_left is not None else None,
            }
        )
    ssl_list = sorted((r for r in rows if r["ssl_days"] is not None), key=lambda r: r["ssl_days"])

    # One query: average latency per day, grouped by the database.
    daily = (
        uptime_results.filter(status="up")
        .annotate(day=TruncDate("checked_at"))
        .values("day")
        .annotate(avg=Avg("value"))
        .order_by("day")
    )
    chart = {
        "labels": [d["day"].isoformat() for d in daily],
        "values": [round(d["avg"] or 0) for d in daily],
    }
    return render(
        request,
        "sites/dashboard.html",
        {"rows": rows, "ssl_list": ssl_list, "chart": chart, "days": DAYS},
    )


def site_detail(request, pk):
    site = get_object_or_404(Site, pk=pk)
    since = timezone.now() - timedelta(days=DAYS)
    uptime_results = Result.objects.filter(
        site_check__site=site, site_check__check_type=Check.Type.UPTIME, checked_at__gte=since
    )
    totals = uptime_results.aggregate(total=Count("id"), up=Count("id", filter=Q(status="up")))
    daily = (
        uptime_results.filter(status="up")
        .annotate(day=TruncDate("checked_at"))
        .values("day")
        .annotate(avg=Avg("value"), worst=Max("value"))
        .order_by("day")
    )
    chart = {
        "labels": [d["day"].isoformat() for d in daily],
        "avg": [round(d["avg"] or 0) for d in daily],
        "worst": [round(d["worst"] or 0) for d in daily],
    }
    ssl_latest = (
        Result.objects.filter(site_check__site=site, site_check__check_type=Check.Type.SSL)
        .order_by("-checked_at")
        .first()
    )
    recent = (
        Result.objects.filter(site_check__site=site)
        .select_related("site_check")
        .order_by("-checked_at")[:20]
    )
    return render(
        request,
        "sites/site_detail.html",
        {
            "site": site,
            "uptime": _percent(totals["up"], totals["total"]),
            "ssl_days": int(ssl_latest.value) if ssl_latest and ssl_latest.value is not None else None,
            "chart": chart,
            "recent": recent,
            "days": DAYS,
        },
    )