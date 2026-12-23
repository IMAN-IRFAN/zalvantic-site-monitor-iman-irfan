from django.core.management.base import BaseCommand

from webapp.alerts.reports import (
    REPORT_DAYS,
    build_site_report,
    render_report_html,
    send_weekly_reports,
)
from webapp.sites.models import Site


class Command(BaseCommand):
    help = "Email the weekly HTML report to each site's alert contacts."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=REPORT_DAYS)
        parser.add_argument(
            "--preview",
            action="store_true",
            help="also save the first site's report as report_preview.html to open in a browser",
        )

    def handle(self, *args, **options):
        if options["preview"]:
            site = Site.objects.filter(is_active=True).order_by("name").first()
            if site:
                html = render_report_html(build_site_report(site, options["days"]))
                with open("report_preview.html", "w", encoding="utf-8") as f:
                    f.write(html)
                self.stdout.write("Saved report_preview.html")
        self.stdout.write(f"Sent {send_weekly_reports(options['days'])} reports")