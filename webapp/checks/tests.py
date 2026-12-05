from unittest.mock import patch

from django.test import TestCase

from webapp.sites.models import Site

from .models import Result
from .runner import run_all_checks


@patch("webapp.checks.runner.check_ssl")
@patch("webapp.checks.runner.check_uptime")
class RunChecksTests(TestCase):
    def fake(self, mock_uptime, mock_ssl):
        mock_uptime.return_value = {"up": True, "status": 200, "latency_ms": 120, "error": None}
        mock_ssl.return_value = {"days_left": 40, "error": None}

    def test_results_are_saved(self, mock_uptime, mock_ssl):
        self.fake(mock_uptime, mock_ssl)
        Site.objects.create(name="Example", url="https://example.com")
        self.assertEqual(run_all_checks(), 2)
        self.assertTrue(Result.objects.filter(status="up", value=120).exists())
        self.assertTrue(Result.objects.filter(status="ok", value=40).exists())

    def test_inactive_site_is_skipped(self, mock_uptime, mock_ssl):
        self.fake(mock_uptime, mock_ssl)
        Site.objects.create(name="Off", url="https://off.example", is_active=False)
        self.assertEqual(run_all_checks(), 0)
        self.assertEqual(Result.objects.count(), 0)