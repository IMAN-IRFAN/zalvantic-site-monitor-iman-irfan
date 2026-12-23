from datetime import timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db.models import Avg, Count, Q
from django.template.loader import render_to_string
from django.utils import timezone

from webapp.checks.models import Check, Result
from webapp.sites.models import Site

REPORT_DAYS = 7


def build_site_report(site, days=REPORT_DAYS):
    since = timezone.now() - timedelta(days=days)
    stats = Result.objects.filter(
        site_check__site=site, site_check__check_type=Check.Type.UPTIME, checked_at__gte=since
    ).aggregate(
        total=Count("id"),
        up=Count("id", filter=Q(status="up")),
        avg_latency=Avg("value", filter=Q(status="up")),
    )
    ssl_latest = (
        Result.objects.filter(site_check__site=site, site_check__check_type=Check.Type.SSL)
        .order_by("-checked_at")
        .first()
    )
    total = stats["total"]
    return {
        "site": site,
        "days": days,
        "checks": total,
        "uptime": round(100 * stats["up"] / total, 2) if total else None,
        "failed_checks": total - stats["up"],
        "avg_latency": round(stats["avg_latency"]) if stats["avg_latency"] is not None else None,
        "ssl_days": int(ssl_latest.value) if ssl_latest and ssl_latest.value is not None else None,
    }


def render_report_html(report):
    return render_to_string("alerts/weekly_report.html", {"report": report})


def render_report_text(report):
    uptime = "no data" if report["uptime"] is None else f"{report['uptime']}%"
    latency = "no data" if report["avg_latency"] is None else f"{report['avg_latency']} ms"
    ssl = "no data" if report["ssl_days"] is None else f"{report['ssl_days']} days"
    return (
        f"Weekly report for {report['site'].name} (last {report['days']} days)\n"
        f"Uptime: {uptime}\n"
        f"Average latency: {latency}\n"
        f"Failed checks: {report['failed_checks']}\n"
        f"SSL certificate expires in: {ssl}\n"
    )


def send_weekly_reports(days=REPORT_DAYS):
    sent = 0
    for site in Site.objects.filter(is_active=True):
        recipients = list(site.contacts.values_list("email", flat=True))
        if not recipients:
            continue
        report = build_site_report(site, days)
        message = EmailMultiAlternatives(
            subject=f"Weekly report: {site.name}",
            body=render_report_text(report),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=recipients,
        )
        message.attach_alternative(render_report_html(report), "text/html")
        message.send()
        sent += 1
    return sent