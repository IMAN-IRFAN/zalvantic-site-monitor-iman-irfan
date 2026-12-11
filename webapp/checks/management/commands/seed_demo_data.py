import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from webapp.checks.models import Check, Result
from webapp.sites.models import Site


class Command(BaseCommand):
    help = "Create synthetic demo sites with fake history to test the dashboard."

    def add_arguments(self, parser):
        parser.add_argument("--sites", type=int, default=10)
        parser.add_argument("--days", type=int, default=30)
        parser.add_argument("--interval", type=int, default=15, help="minutes between checks")
        parser.add_argument("--clear", action="store_true", help="delete the demo sites")

    def handle(self, *args, **options):
        if options["clear"]:
            deleted, _ = Site.objects.filter(name__startswith="Demo ").delete()
            self.stdout.write(f"Deleted {deleted} objects")
            return

        random.seed(42)
        now = timezone.now()
        steps = options["days"] * 24 * 60 // options["interval"]

        # checked_at is auto_now_add, which would overwrite our back-dated times
        field = Result._meta.get_field("checked_at")
        field.auto_now_add = False
        try:
            for n in range(1, options["sites"] + 1):
                site, _ = Site.objects.get_or_create(
                    name=f"Demo {n}", defaults={"url": f"https://demo-{n}.invalid"}
                )
                uptime_check, _ = Check.objects.get_or_create(site=site, check_type=Check.Type.UPTIME)
                ssl_check, _ = Check.objects.get_or_create(site=site, check_type=Check.Type.SSL)
                if uptime_check.results.exists():
                    continue
                base_latency = random.randint(80, 400)
                ssl_days = random.randint(10, 90)
                rows = []
                for i in range(steps):
                    when = now - timedelta(minutes=options["interval"] * (steps - i))
                    down = random.random() < 0.01
                    rows.append(
                        Result(
                            site_check=uptime_check,
                            status="down" if down else "up",
                            value=None if down else base_latency + random.randint(-30, 60),
                            checked_at=when,
                        )
                    )
                    if i % 24 == 0:
                        rows.append(
                            Result(
                                site_check=ssl_check,
                                status="ok",
                                value=ssl_days + (now - when).days,
                                checked_at=when,
                            )
                        )
                Result.objects.bulk_create(rows, batch_size=2000)
        finally:
            field.auto_now_add = True
        self.stdout.write(f"Done. Total results in database: {Result.objects.count()}")