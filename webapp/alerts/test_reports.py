from datetime import timedelta

from django.core import mail
from django.test import TestCase
from django.utils import timezone

from webapp.checks.models import Check, Result
from webapp.sites.models import Site

from .models import AlertContact
from .reports import build_site_report, send_weekly_reports


class ReportTests(TestCase):
    def setUp(self):
        self.site = Site.objects.create(name="Shop", url="https://shop.example")
        self.uptime = Check.objects.create(site=self.site, check_type=Check.Type.UPTIME)
        self.ssl = Check.objects.create(site=self.site, check_type=Check.Type.SSL)
        for status, value in [("up", 100), ("up", 200), ("up", 300), ("down", None)]:
            Result.objects.create(site_check=self.uptime, status=status, value=value)
        Result.objects.create(site_check=self.ssl, status="ok", value=42)

    def test_report_numbers(self):
        report = build_site_report(self.site)
        self.assertEqual(report["uptime"], 75.0)
        self.assertEqual(report["avg_latency"], 200)
        self.assertEqual(report["ssl_days"], 42)
        self.assertEqual(report["failed_checks"], 1)

    def test_old_results_are_ignored(self):
        Result.objects.filter(site_check=self.uptime).update(
            checked_at=timezone.now() - timedelta(days=30)
        )
        self.assertIsNone(build_site_report(self.site)["uptime"])

    def test_report_is_sent_as_html_email(self):
        AlertContact.objects.create(site=self.site, email="owner@example.com")
        self.assertEqual(send_weekly_reports(), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["owner@example.com"])
        self.assertIn("Shop", message.subject)
        self.assertEqual(message.alternatives[0][1], "text/html")
        self.assertIn("75.0", message.alternatives[0][0])

    def test_site_without_contacts_gets_no_report(self):
        self.assertEqual(send_weekly_reports(), 0)
        self.assertEqual(len(mail.outbox), 0)