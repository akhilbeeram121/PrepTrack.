from django.core.management.base import BaseCommand

from planner.models import PlanSettings
from planner.services import clock, planning


class Command(BaseCommand):
    help = "Create the 26-week plan. Default: demo data (24 days of realistic history). Use --fresh for a clean start today."

    def add_arguments(self, parser):
        parser.add_argument("--fresh", action="store_true", help="Start a clean plan from today with no history.")
        parser.add_argument("--if-empty", action="store_true", help="Only seed when no plan exists yet.")
        parser.add_argument("--days", type=int, default=21, help="Approximate days of demo history (default 21).")

    def handle(self, *args, **options):
        if options["if_empty"] and PlanSettings.load() is not None:
            self.stdout.write("A plan already exists; leaving your data untouched.")
            return
        today = clock.today()
        if options["fresh"]:
            settings = planning.start_fresh(today)
            self.stdout.write(self.style.SUCCESS(f"Fresh plan created: {settings.start_date} -> {settings.deadline}"))
        else:
            settings = planning.seed_demo(today, days_in=max(1, min(options["days"], 120)))
            self.stdout.write(self.style.SUCCESS(f"Demo plan created: {settings.start_date} -> {settings.deadline}"))
