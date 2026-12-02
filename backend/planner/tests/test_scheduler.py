from datetime import date, timedelta

from django.test import TestCase

from planner.tests.base import ScopedTestCase

from planner.models import DayCapacity, DaySnapshot, PlanSettings, Task, TaskEvent
from planner.services import planning, scheduler
from planner.services.clock import daterange

START = date(2026, 1, 5)  # a Monday


def day_load(day: date, today: date) -> tuple[int, int]:
    settings = PlanSettings.load()
    used = scheduler.used_minutes(day) if day == today else 0
    return used + scheduler.scheduled_minutes(day), scheduler.capacity_for(settings, day)


class SchedulerTestCase(ScopedTestCase):
    def setUp(self):
        self.settings = planning.build_plan(START)
        scheduler.sync(START, force=True)

    def assertWithinBudgets(self, today: date):
        for day in daterange(today, self.settings.deadline):
            load, cap = day_load(day, today)
            self.assertLessEqual(load, cap, f"{day} has {load} min scheduled but a {cap} min budget")

    # ------------------------------------------------------------------ plan

    def test_plan_spans_26_weeks_and_respects_the_daily_limit(self):
        self.assertEqual(self.settings.deadline, START + timedelta(days=26 * 7 - 1))
        self.assertGreater(Task.objects.count(), 350)
        self.assertEqual(Task.objects.filter(kind=Task.Kind.ASSESSMENT).count(), 26)
        self.assertWithinBudgets(START)
        self.assertFalse(Task.objects.filter(scheduled_date__isnull=True).exists())

    # ------------------------------------------------------------------ missed work

    def test_missed_tasks_are_rescheduled_automatically(self):
        first_day = list(Task.objects.filter(scheduled_date=START))
        self.assertTrue(first_day)
        tomorrow = START + timedelta(days=1)
        result = scheduler.sync(tomorrow)
        self.assertEqual(result.missed, len(first_day))
        for task in first_day:
            task.refresh_from_db()
            self.assertEqual(task.missed_count, 1)
            self.assertGreaterEqual(task.scheduled_date, tomorrow)
        self.assertEqual(TaskEvent.objects.filter(type=TaskEvent.Type.MISSED).count(), len(first_day))
        self.assertWithinBudgets(tomorrow)

    def test_sync_is_idempotent_within_a_day(self):
        tomorrow = START + timedelta(days=1)
        scheduler.sync(tomorrow)
        again = scheduler.sync(tomorrow)
        self.assertFalse(again.ran)
        self.assertEqual(TaskEvent.objects.filter(type=TaskEvent.Type.MISSED).values("task").distinct().count(), TaskEvent.objects.filter(type=TaskEvent.Type.MISSED).count())

    def test_missing_a_whole_week_never_breaks_the_limit_or_deadline(self):
        later = START + timedelta(days=9)
        scheduler.sync(later)
        self.assertWithinBudgets(later)
        self.assertFalse(Task.objects.filter(status=Task.Status.PENDING, scheduled_date__gt=self.settings.deadline).exists())
        self.assertFalse(Task.objects.filter(status=Task.Status.PENDING, scheduled_date__lt=later).exists())

    def test_important_missed_work_goes_first(self):
        tomorrow = START + timedelta(days=1)
        critical = Task.objects.filter(scheduled_date=START, priority=Task.Priority.CRITICAL).first()
        self.assertIsNotNone(critical)
        scheduler.sync(tomorrow)
        critical.refresh_from_db()
        self.assertEqual(critical.scheduled_date, tomorrow, "critical missed work should be rescheduled to the next day")

    def test_snapshot_is_written_for_closed_days(self):
        planned = sum(Task.objects.filter(scheduled_date=START).values_list("estimated_minutes", flat=True))
        scheduler.sync(START + timedelta(days=1))
        snap = DaySnapshot.objects.get(date=START)
        self.assertEqual(snap.planned_minutes, planned)
        self.assertEqual(snap.missed_minutes, planned)
        self.assertEqual(snap.completed_minutes, 0)

    # ------------------------------------------------------------------ study more today

    def test_extend_today_pulls_upcoming_tasks_and_keeps_the_new_budget(self):
        _, pulled = scheduler.extend_today(START, 60)
        self.assertTrue(pulled)
        self.assertEqual(DayCapacity.objects.get(date=START).minutes, 240)
        for task in pulled:
            task.refresh_from_db()
            self.assertEqual(task.scheduled_date, START)
            self.assertTrue(task.pinned)
        load, cap = day_load(START, START)
        self.assertLessEqual(load, cap)
        self.assertGreater(load, 180)
        self.assertWithinBudgets(START)

    def test_pulling_a_task_into_a_full_day_needs_explicit_extension(self):
        future = Task.objects.filter(scheduled_date=START + timedelta(days=2)).order_by("sequence").first()
        free = scheduler.free_minutes(self.settings, START, START)
        if future.estimated_minutes <= free:
            scheduler.set_today_budget(START, scheduler.scheduled_minutes(START))
        with self.assertRaises(scheduler.NeedsMoreTime):
            scheduler.move_task(START, future, START)
        scheduler.move_task(START, future, START, extend=True)
        future.refresh_from_db()
        self.assertEqual(future.scheduled_date, START)
        load, cap = day_load(START, START)
        self.assertEqual(load, cap)

    def test_pulled_but_unfinished_task_returns_to_its_planned_day(self):
        for task in Task.objects.filter(scheduled_date=START):
            scheduler.complete_task(START, task)
        future = Task.objects.filter(scheduled_date=START + timedelta(days=3)).order_by("sequence").first()
        scheduler.move_task(START, future, START, extend=True)
        scheduler.sync(START + timedelta(days=1))
        future.refresh_from_db()
        self.assertEqual(future.missed_count, 0)
        self.assertEqual(future.scheduled_date, future.planned_date)
        self.assertTrue(TaskEvent.objects.filter(task=future, type=TaskEvent.Type.RETURNED).exists())

    def test_completion_frees_nothing_but_reopen_keeps_task_today(self):
        task = Task.objects.filter(scheduled_date=START).first()
        scheduler.complete_task(START, task)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.COMPLETED)
        scheduler.reopen_task(START, task)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.PENDING)
        self.assertEqual(task.scheduled_date, START)
        self.assertWithinBudgets(START)

    def test_postpone_respects_the_requested_date(self):
        task = Task.objects.filter(scheduled_date=START).first()
        target = START + timedelta(days=4)
        scheduler.move_task(START, task, target)
        task.refresh_from_db()
        self.assertGreaterEqual(task.scheduled_date, target)
        self.assertEqual(task.not_before, target)

    def test_lighter_day_pushes_work_forward(self):
        scheduler.set_today_budget(START, 60)
        load, cap = day_load(START, START)
        self.assertEqual(cap, 60)
        self.assertLessEqual(load, 60)
        self.assertWithinBudgets(START)

    # ------------------------------------------------------------------ deadline

    def test_short_deadline_drops_least_important_work_first(self):
        self.settings.deadline = START + timedelta(days=40)
        self.settings.save()
        scheduler.replan(START, self.settings)
        self.assertFalse(Task.objects.filter(scheduled_date__gt=self.settings.deadline).exists())
        overflow = Task.objects.filter(status=Task.Status.PENDING, scheduled_date__isnull=True)
        self.assertTrue(overflow.exists())
        if overflow.filter(priority=Task.Priority.CRITICAL).exists():
            self.assertFalse(Task.objects.filter(scheduled_date__isnull=False, priority=Task.Priority.LOW).exists())
        self.assertWithinBudgets(START)
        # Extending the deadline brings the work back.
        self.settings.deadline = START + timedelta(days=26 * 7 - 1)
        self.settings.save()
        scheduler.replan(START, self.settings)
        self.assertFalse(Task.objects.filter(status=Task.Status.PENDING, scheduled_date__isnull=True).exists())

    def test_daily_limit_change_reflows_plan(self):
        self.settings.daily_limit_minutes = 120
        self.settings.save()
        scheduler.replan(START, self.settings)
        for day in daterange(START, self.settings.deadline):
            load, cap = day_load(day, START)
            self.assertLessEqual(load, 120)


class DemoSeedTestCase(ScopedTestCase):
    def test_demo_has_history_and_valid_schedule(self):
        today = date(2026, 3, 4)
        settings = planning.seed_demo(today)
        self.assertEqual(settings.start_date.weekday(), 0)
        self.assertGreater(Task.objects.filter(status=Task.Status.COMPLETED).count(), 30)
        self.assertTrue(Task.objects.filter(missed_count__gt=0).exists())
        self.assertGreaterEqual(DaySnapshot.objects.count(), 20)
        for day in daterange(today, settings.deadline):
            load, cap = day_load(day, today)
            self.assertLessEqual(load, cap)
