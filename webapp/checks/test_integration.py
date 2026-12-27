import functools
import tempfile
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from webapp.alerts.models import AlertContact
from webapp.checks.models import Result
from webapp.sites.models import Site


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class EndToEndTests(TestCase):
    def test_check_dashboard_and_outage_flow(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "index.html").write_text("<h1>ok</h1>")
            handler = functools.partial(QuietHandler, directory=folder)
            server = HTTPServer(("127.0.0.1", 0), handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = f"http://127.0.0.1:{server.server_port}/index.html"

            site = Site.objects.create(name="Integration Site", url=url)
            AlertContact.objects.create(site=site, email="owner@example.com")

            # 1. the site is up: the check runs and the result is saved
            call_command("run_checks")
            self.assertTrue(
                Result.objects.filter(
                    site_check__site=site, site_check__check_type="uptime", status="up"
                ).exists()
            )

            # 2. the dashboard shows the site
            self.assertContains(self.client.get(reverse("dashboard")), "Integration Site")

            server.shutdown()
            server.server_close()

        # 3. the site goes down: exactly one uptime alert after two failures
        call_command("run_checks")
        call_command("run_checks")
        alerts = [m for m in mail.outbox if "ALERT" in m.subject and "Uptime" in m.subject]
        self.assertEqual(len(alerts), 1)