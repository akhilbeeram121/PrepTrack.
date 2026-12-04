"""One-time cleanup of task history rows (planner_taskevent) across every learner.

The daily close now keeps automatic history for EVENT_RETENTION_DAYS and no longer logs
knock-on moves (tasks that shifted only because another task moved). This command applies
the same rules to rows written before that change. It is a dry run unless --yes is given.

    manage.py prune_task_events                 # report what would go (nothing deleted)
    manage.py prune_task_events --cascades      # also legacy knock-on moves of any age
    manage.py prune_task_events --cascades --yes

Rows the learner wrote (completed, reopened, skipped, their own moves, pulls, postpones,
custom tasks) are never touched. Run it against the session pooler (MIGRATE_DATABASE_URL)
after a fresh backup; see README "Housekeeping: task history".
"""
from __future__ import annotations

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, F

from ...models import TaskEvent
from ...services import clock, scheduler


class Command(BaseCommand):
    help = "Delete automatic task-history rows past the retention window (dry run without --yes)."

    def add_arguments(self, parser):
        parser.add_argument("--older-than", type=int, default=scheduler.EVENT_RETENTION_DAYS, metavar="DAYS",
                            help=f"Delete automatic rows older than DAYS days (default {scheduler.EVENT_RETENTION_DAYS}).")
        parser.add_argument("--cascades", action="store_true",
                            help="Also delete legacy knock-on moves of any age (automatic 'rescheduled' rows whose "
                                 "task was not overdue), which the scheduler no longer writes.")
        parser.add_argument("--batch", type=int, default=5000, metavar="N", help="Delete N rows per statement (default 5000).")
        parser.add_argument("--yes", action="store_true", help="Actually delete. Without it the command only reports.")

    def handle(self, *args, **options):
        if options["older_than"] < 0 or options["batch"] < 1:
            raise CommandError("--older-than must be 0 or more days and --batch at least 1.")
        cutoff = clock.today() - timedelta(days=options["older_than"])
        every = TaskEvent.unscoped
        rules = [(f"Automatic rows older than {options['older_than']} days (before {cutoff:%Y-%m-%d})",
                  scheduler.automatic_events(every).filter(occurred_on__lt=cutoff))]
        if options["cascades"]:
            rules.append(("Legacy knock-on moves (any age)",
                          every.filter(type=TaskEvent.Type.RESCHEDULED, from_date__gte=F("occurred_on")).exclude(note=scheduler.USER_MOVE_NOTE)))
        doomed = rules[0][1]
        for _, queryset in rules[1:]:
            doomed = doomed | queryset

        mode = "deleting" if options["yes"] else "dry run: nothing is deleted; add --yes to delete"
        self.stdout.write(f"Task history cleanup ({mode})")
        for label, queryset in rules:
            by_type = {row["type"]: row["n"] for row in queryset.values("type").annotate(n=Count("id")).order_by("type")}
            self.stdout.write(f"  {label}: {sum(by_type.values()):,}")
            if by_type:
                self.stdout.write("      " + ", ".join(f"{kind} {n:,}" for kind, n in by_type.items()))
        total, kept = doomed.count(), every.count()
        verb = "will be" if options["yes"] else "would be"
        self.stdout.write(f"  Total: {total:,} of {kept:,} history rows {verb} deleted")
        if not options["yes"]:
            self.stdout.write(self.style.WARNING("Dry run: no rows were deleted."))
            return

        deleted = batches = 0
        while True:
            ids = list(doomed.order_by("id").values_list("id", flat=True)[: options["batch"]])
            if not ids:
                break
            count, _ = every.filter(id__in=ids).delete()
            deleted += count
            batches += 1
        self.stdout.write(self.style.SUCCESS(f"Deleted {deleted:,} rows in {batches} batch{'es' if batches != 1 else ''}. "
                                             f"Postgres reuses the space; the reported table size shrinks after VACUUM."))
