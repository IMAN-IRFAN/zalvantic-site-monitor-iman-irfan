from apscheduler.schedulers.blocking import BlockingScheduler
from django.core.management.base import BaseCommand

from webapp.checks.runner import run_all_checks


class Command(BaseCommand):
    help = "Run uptime and SSL checks for all active sites and save the results."

    def add_arguments(self, parser):
        parser.add_argument(
            "--every", type=float, default=None, help="repeat every N minutes (default: run once)"
        )

    def run_once(self):
        self.stdout.write(f"Saved {run_all_checks()} results")

    def handle(self, *args, **options):
        self.run_once()
        if options["every"] is None:
            return
        scheduler = BlockingScheduler()
        scheduler.add_job(self.run_once, "interval", minutes=options["every"])
        self.stdout.write(f"Running every {options['every']} minutes (Ctrl+C to stop)")
        try:
            scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            self.stdout.write("Stopped")