"""Task history retention: the daily close prunes old automatic rows for the active plan only,
and the prune_task_events command cleans legacy rows across learners (dry run by default)."""
from datetime import date, timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command

from planner import tenancy
from planner.models import Task, TaskEvent
from planner.services import analytics, planning, scheduler
from planner.tests.base import ScopedTestCase

START = date(2026, 1, 5)  # a Monday
OLD = START - timedelta(days=scheduler.EVENT_RETENTION_DAYS + 10)
RECENT = START - timedelta(days=10)
Type = TaskEvent.Type


def history(task: Task, kind: str, occurred_on: date, *, from_date=None, to_date=None, note: str = "") -> TaskEvent:
    return TaskEvent.unscoped.create(task=task, type=kind, occurred_on=occurred_on, from_date=from_date, to_date=to_date, note=note)


class HistoryRetentionTests(ScopedTestCase):
    def setUp(self):
        self.plan = planning.build_plan(START)
        scheduler.sync(START, force=True)
        self.task = Task.objects.filter(scheduled_date=START + timedelta(days=3)).order_by("sequence").first()
        self.rows = {
            "old_missed": history(self.task, Type.MISSED, OLD, from_date=OLD - timedelta(days=1), to_date=OLD),
            "old_cascade": history(self.task, Type.RESCHEDULED, OLD, from_date=OLD, to_date=OLD + timedelta(days=1), note="Daily auto-reschedule"),
            "old_companion": history(self.task, Type.RESCHEDULED, OLD, from_date=OLD - timedelta(days=1), to_date=OLD, note="Daily auto-reschedule"),
            "old_done": history(self.task, Type.COMPLETED, OLD, to_date=OLD),
            "old_user_move": history(self.task, Type.RESCHEDULED, OLD, from_date=OLD + timedelta(days=2), to_date=OLD + timedelta(days=1), note=scheduler.USER_MOVE_NOTE),
            "recent_missed": history(self.task, Type.MISSED, RECENT, from_date=RECENT - timedelta(days=1), to_date=RECENT),
            "recent_cascade": history(self.task, Type.RESCHEDULED, RECENT, from_date=RECENT, to_date=RECENT + timedelta(days=1), note="After your change"),
            "recent_overflow": history(self.task, Type.OVERFLOW, RECENT, from_date=RECENT),
        }

    def remaining(self) -> set[str]:
        alive = set(TaskEvent.unscoped.filter(id__in=[r.id for r in self.rows.values()]).values_list("id", flat=True))
        return {name for name, row in self.rows.items() if row.id in alive}

    # ------------------------------------------------------------------ daily close

    def test_daily_close_prunes_old_automatic_rows_and_keeps_your_actions(self):
        scheduler.sync(START + timedelta(days=1))
        self.assertEqual(self.remaining(), {"old_done", "old_user_move", "recent_missed", "recent_cascade", "recent_overflow"})
        # Idempotent: a second close the same day changes nothing (and doesn't even run).
        self.assertFalse(scheduler.sync(START + timedelta(days=1)).ran)
        self.assertEqual(len(self.remaining()), 5)

    def test_daily_close_touches_only_the_active_plan(self):
        other = get_user_model().objects.create(username="someone-else")
        other_plan = planning.build_plan(START, user=other)
        other_task = Task.objects.filter(scheduled_date=START).first()
        stale = history(other_task, Type.MISSED, OLD, from_date=OLD - timedelta(days=1))
        tenancy.use_plan(self.plan)
        scheduler.sync(START + timedelta(days=1))
        self.assertTrue(TaskEvent.unscoped.filter(id=stale.id).exists(), "another learner's history must not be pruned")
        self.assertNotIn("old_missed", self.remaining())
        tenancy.use_plan(other_plan)
        scheduler.sync(START + timedelta(days=1))
        self.assertFalse(TaskEvent.unscoped.filter(id=stale.id).exists())

    def test_pages_still_work_on_pruned_history(self):
        first_day = {t.id for t in Task.objects.filter(scheduled_date=START)}
        tomorrow = START + timedelta(days=1)
        scheduler.sync(tomorrow)
        # Schedule log: today's misses and the recent rows; old entries are the learner's own only.
        log = analytics.schedule_overview(self.plan, tomorrow)["events"]
        self.assertTrue(first_day <= {e["task"]["id"] for e in log})
        window = tomorrow - timedelta(days=scheduler.EVENT_RETENTION_DAYS)
        old_entries = [e for e in log if e["occurred_on"] < window]
        self.assertEqual([(e["type"], e["note"]) for e in old_entries], [(Type.RESCHEDULED, scheduler.USER_MOVE_NOTE)])
        # Planner history for the missed day, and the task drawer's timeline.
        self.assertEqual({t["id"] for t in analytics.day_detail(self.plan, START, tomorrow)["missed"]}, first_day)
        drawer = [e.type for e in self.task.events.all()[:30]]
        self.assertEqual(sorted(drawer), sorted([Type.COMPLETED, Type.RESCHEDULED, Type.MISSED, Type.RESCHEDULED, Type.OVERFLOW]))

    # ------------------------------------------------------------------ command

    def run_command(self, *args) -> str:
        out = StringIO()
        with mock.patch("planner.services.clock.today", return_value=START):
            call_command("prune_task_events", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_reports_and_deletes_nothing(self):
        before = TaskEvent.unscoped.count()
        output = self.run_command()
        self.assertIn("dry run", output)
        self.assertIn("Automatic rows older than 90 days", output)
        self.assertIn("missed 1, rescheduled 2", output)  # old_missed, old_cascade, old_companion
        self.assertEqual(TaskEvent.unscoped.count(), before)
        self.assertEqual(self.remaining(), set(self.rows))

    def test_yes_deletes_old_automatic_rows_only(self):
        output = self.run_command("--yes")
        self.assertIn("Deleted 3 rows in 1 batch", output)
        self.assertEqual(self.remaining(), {"old_done", "old_user_move", "recent_missed", "recent_cascade", "recent_overflow"})

    def test_cascades_flag_removes_legacy_knock_on_moves_of_any_age_but_keeps_companions(self):
        output = self.run_command("--cascades", "--older-than", "1000", "--batch", "1", "--yes")
        self.assertIn("Legacy knock-on moves (any age): 2", output)  # old_cascade, recent_cascade
        self.assertIn("Deleted 2 rows in 2 batches", output)
        self.assertEqual(self.remaining(), set(self.rows) - {"old_cascade", "recent_cascade"})
        self.assertIn("old_companion", self.remaining(), "the row that says where a missed task landed is not a cascade")
        self.assertIn("old_user_move", self.remaining())
