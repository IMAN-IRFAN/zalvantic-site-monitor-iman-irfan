from datetime import timedelta

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from webapp.checks.models import Check, Result
from webapp.sites.models import Site


def make_site(name, up=3, down=1, ssl_days=40):
    site = Site.objects.create(name=name, url=f"https://{name.lower()}.example")
    uptime = Check.objects.create(site=site, check_type=Check.Type.UPTIME)
    ssl = Check.objects.create(site=site, check_type=Check.Type.SSL)
    for _ in range(up):
        Result.objects.create(site_check=uptime, status="up", value=100)
    for _ in range(down):
        Result.objects.create(site_check=uptime, status="down", value=None)
    Result.objects.create(site_check=ssl, status="ok", value=ssl_days)
    return site


class DashboardTests(TestCase):
    def test_empty_dashboard_loads(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No active sites yet")

    def test_uptime_latency_and_ssl_values(self):
        make_site("Alpha", up=3, down=1, ssl_days=40)
        row = self.client.get(reverse("dashboard")).context["rows"][0]
        self.assertEqual(row["uptime"], 75.0)
        self.assertEqual(row["latency"], 100)
        self.assertEqual(row["ssl_days"], 40)

    def test_results_older_than_30_days_are_ignored(self):
        site = make_site("Beta", up=1, down=0)
        Result.objects.filter(site_check__site=site, site_check__check_type="uptime").update(
            checked_at=timezone.now() - timedelta(days=45)
        )
        row = self.client.get(reverse("dashboard")).context["rows"][0]
        self.assertIsNone(row["uptime"])

    def test_ssl_list_is_sorted_soonest_first(self):
        make_site("Far", ssl_days=80)
        make_site("Near", ssl_days=5)
        ssl_list = self.client.get(reverse("dashboard")).context["ssl_list"]
        self.assertEqual([r["site"].name for r in ssl_list], ["Near", "Far"])

    def count_queries(self):
        with CaptureQueriesContext(connection) as ctx:
            self.client.get(reverse("dashboard"))
        return len(ctx)

    def test_query_count_does_not_grow_with_more_sites(self):
        make_site("One")
        few = self.count_queries()
        for i in range(9):
            make_site(f"Extra{i}")
        self.assertEqual(few, self.count_queries())


class SiteDetailTests(TestCase):
    def test_detail_page_values(self):
        site = make_site("Gamma", up=3, down=1, ssl_days=25)
        response = self.client.get(reverse("site_detail", args=[site.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["uptime"], 75.0)
        self.assertEqual(response.context["ssl_days"], 25)

    def test_unknown_site_is_404(self):
        self.assertEqual(self.client.get(reverse("site_detail", args=[9999])).status_code, 404)