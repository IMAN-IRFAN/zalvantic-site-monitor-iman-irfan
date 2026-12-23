from django.core.management.base import BaseCommand

from webapp.alerts.logic import process_result
from webapp.alerts.models import AlertContact
from webapp.checks.models import Check, Result
from webapp.sites.models import Site

DEMO_NAME = "Outage Demo"


class Command(BaseCommand):
    help = "Simulate an outage to show one alert and one recovery email."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="remove the demo site")

    def handle(self, *args, **options):
        if options["clear"]:
            Site.objects.filter(name=DEMO_NAME).delete()
            self.stdout.write("Removed the demo site")
            return

        site, _ = Site.objects.get_or_create(
            name=DEMO_NAME, defaults={"url": "https://outage-demo.invalid"}
        )
        AlertContact.objects.get_or_create(site=site, email="owner@example.com")
        check, _ = Check.objects.get_or_create(site=site, check_type=Check.Type.UPTIME)
        for status in ["up", "down", "down", "down", "down", "up", "up"]:
            result = Result.objects.create(site_check=check, status=status, value=None)
            action = process_result(result)
            self.stdout.write(f"check result: {status:<5} -> {action or 'no email'}")