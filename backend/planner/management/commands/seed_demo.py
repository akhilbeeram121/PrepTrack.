from django.core.management.base import BaseCommand

from planner import tenancy
from planner.models import PlanSettings
from planner.services import clock, planning


class Command(BaseCommand):
    help = (
        "Create the local learner's 26-week plan. Default: demo data (about 3 weeks of realistic history). "
        "Use --fresh for a clean start today and --stack java for the Java full-stack path."
    )

    def add_arguments(self, parser):
        parser.add_argument("--fresh", action="store_true", help="Start a clean plan from today with no history.")
        parser.add_argument("--if-empty", action="store_true", help="Only seed when no plan exists yet.")
        parser.add_argument("--days", type=int, default=21, help="Approximate days of demo history (default 21).")
        parser.add_argument("--stack", choices=[value for value, _ in PlanSettings.Stack.choices], default="python",
                            help="Main full-stack track (the other one becomes optional).")

    def handle(self, *args, **options):
        user = planning.local_user()
        with tenancy.activate(user=user.id):
            if options["if_empty"] and PlanSettings.unscoped.filter(user=user).exists():
                self.stdout.write("A plan already exists; leaving your data untouched.")
                return
            today = clock.today()
            if options["fresh"]:
                settings = planning.start_fresh(today, user=user, stack=options["stack"])
                self.stdout.write(self.style.SUCCESS(f"Fresh {settings.stack} plan created: {settings.start_date} -> {settings.deadline}"))
            else:
                settings = planning.seed_demo(today, days_in=max(1, min(options["days"], 120)), user=user, stack=options["stack"])
                self.stdout.write(self.style.SUCCESS(f"Demo {settings.stack} plan created: {settings.start_date} -> {settings.deadline}"))
