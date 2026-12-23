from django.test import TestCase

# Create your tests here.
from django.core import mail
from django.test import TestCase

from webapp.alerts.logic import process_result
from webapp.checks.models import Check, Result
from webapp.sites.models import Site

from .models import AlertContact


class HysteresisTests(TestCase):
    def setUp(self):
        self.site = Site.objects.create(name="Shop", url="https://shop.example")
        AlertContact.objects.create(site=self.site, email="owner@example.com")
        self.check = Check.objects.create(site=self.site, check_type=Check.Type.UPTIME)

    def record(self, status):
        result = Result.objects.create(site_check=self.check, status=status, value=None)
        return process_result(result)

    def test_single_failure_sends_nothing(self):
        self.assertIsNone(self.record("down"))
        self.assertEqual(len(mail.outbox), 0)

    def test_two_failures_send_one_alert(self):
        self.record("down")
        self.assertEqual(self.record("down"), "alert")
        self.assertEqual(len(mail.outbox), 1)

    def test_outage_sends_one_alert_and_one_recovery(self):
        for _ in range(6):
            self.record("down")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.record("up"), "recovery")
        self.record("up")
        self.record("up")
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("ALERT", mail.outbox[0].subject)
        self.assertIn("RECOVERED", mail.outbox[1].subject)

    def test_blip_between_successes_sends_nothing(self):
        self.record("down")
        self.record("up")
        self.record("down")
        self.assertEqual(len(mail.outbox), 0)

    def test_no_contacts_no_email(self):
        AlertContact.objects.all().delete()
        self.record("down")
        self.record("down")
        self.assertEqual(len(mail.outbox), 0)

    def test_ssl_expiring_soon_counts_as_failure(self):
        ssl = Check.objects.create(site=self.site, check_type=Check.Type.SSL)
        first = Result.objects.create(site_check=ssl, status="ok", value=5)
        second = Result.objects.create(site_check=ssl, status="ok", value=4)
        process_result(first)
        self.assertEqual(process_result(second), "alert")