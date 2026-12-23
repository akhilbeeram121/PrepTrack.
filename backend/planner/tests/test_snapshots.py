"""Pins the JSON of every read endpoint and the number of SQL statements behind it.

The data-loading optimizations (lighter querysets, shared per-request loads) must not change
a single response field. Each endpoint's normalized JSON is committed under ``snapshots/``;
any difference fails with a diff. After a deliberate change, regenerate with::

    PREPTRACK_UPDATE_SNAPSHOTS=1 .venv/bin/python manage.py test planner.tests.test_snapshots

Volatile values (row ids, timestamps, the CSRF token) are replaced by placeholders so the
snapshots are stable across databases. ``BUDGETS`` caps the SQL statements per endpoint and
``FORBIDDEN_COLUMNS`` lists heavy columns an endpoint must not fetch outside its hydration
query, so an accidental ``select *`` is caught here instead of on the egress bill.
"""
from __future__ import annotations

import difflib
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from django.db import connection
from django.test import Client, override_settings
from django.test.utils import CaptureQueriesContext

from planner.services import planning
from planner.tests.base import ScopedTestCase

FIXED_TODAY = date(2025, 3, 10)  # a Monday, three weeks into the demo plan
FIXTURE_DATASET = Path(__file__).resolve().parents[3] / "e2e" / "fixtures" / "company_questions.json"
SNAPSHOT_DIR = Path(__file__).parent / "snapshots"
UPDATE = os.environ.get("PREPTRACK_UPDATE_SNAPSHOTS") == "1"

ENDPOINTS = {
    "meta": "/api/meta/",
    "dashboard": "/api/dashboard/",
    "day-today": f"/api/day/{FIXED_TODAY.isoformat()}/",
    "day-past": f"/api/day/{(FIXED_TODAY - timedelta(days=3)).isoformat()}/",
    "day-future": f"/api/day/{(FIXED_TODAY + timedelta(days=3)).isoformat()}/",
    "schedule": "/api/schedule/",
    "progress": "/api/progress/",
    "roadmap": "/api/roadmap/",
    "assessments": "/api/assessments/",
    "assessment-1": "/api/assessments/1/",
    "practice": "/api/practice/",
    "today": "/api/today/",
}

# Maximum SQL statements per endpoint (steady state: the daily sync already ran today).
# Filled in task by task as each loader is slimmed down.
BUDGETS: dict[str, int] = {
    "meta": 5,
    "dashboard": 10,
    "day-today": 12,
    "day-past": 12,
    "day-future": 11,
    "progress": 10,
    "schedule": 8,
    "roadmap": 11,
    "assessments": 12,
    "assessment-1": 10,
    "practice": 5,
    "today": 6,
}

# Heavy columns that must not appear in an endpoint's SQL, except in at most ``allowed``
# queries (the ones that build full task dicts for the few rows a page lists).
TASK_TEXT = [("planner_task", "description"), ("planner_task", "links"), ("planner_task", "notes")]
TOPIC_TEXT = [("planner_topic", "summary"), ("planner_topic", "resources"), ("planner_topic", "practice_links")]
SOLUTION = [("planner_practicerecord", "solution")]
ANSWERS = [("planner_assessmentattempt", "answers"), ("planner_assessmentattempt", "question_ids")]
FORBIDDEN_COLUMNS: dict[str, list[dict]] = {
    "dashboard": [{"columns": TASK_TEXT + TOPIC_TEXT, "allowed": 1}],
    "progress": [{"columns": TASK_TEXT + TOPIC_TEXT, "allowed": 1}],
    "schedule": [{"columns": TASK_TEXT + TOPIC_TEXT, "allowed": 1}],
    # The roadmap shows each topic's summary, but never a task's text.
    "roadmap": [{"columns": TASK_TEXT + TOPIC_TEXT[1:], "allowed": 0}],
    # A day lists its own tasks, missed/next-up tasks and optional lessons in full; never topic text.
    "day-today": [{"columns": TASK_TEXT, "allowed": 3}, {"columns": TOPIC_TEXT, "allowed": 0}],
    "day-past": [{"columns": TASK_TEXT, "allowed": 3}, {"columns": TOPIC_TEXT, "allowed": 0}],
    "day-future": [{"columns": TASK_TEXT, "allowed": 2}, {"columns": TOPIC_TEXT, "allowed": 0}],
    # The assessments list needs each week's solved count, never the saved solution text or quiz answers.
    "assessments": [{"columns": TASK_TEXT + TOPIC_TEXT + SOLUTION + ANSWERS, "allowed": 0}],
    # A quiz page lists its revision tasks and the covered topics' mock links.
    "assessment-1": [{"columns": TASK_TEXT, "allowed": 1}, {"columns": TOPIC_TEXT[:2], "allowed": 0}],
    # The question bank fetches solution text for the page it shows, not for every record.
    "practice": [{"columns": SOLUTION, "allowed": 1}],
}

VOLATILE_KEYS = {"id", "attempt_id", "csrf_token", "created_at", "completed_at", "submitted_at", "generated_at"}


def normalize(value):
    """Replace ids and timestamps with placeholders, recursively."""
    if isinstance(value, dict):
        out = {}
        for key, inner in value.items():
            if key in VOLATILE_KEYS or key.endswith("_id"):
                out[key] = None if inner is None else "<id>"
            elif key.endswith("_ids") and isinstance(inner, list):
                out[key] = f"<{len(inner)} ids>"
            else:
                out[key] = normalize(inner)
        return out
    if isinstance(value, list):
        return [normalize(v) for v in value]
    return value


def dumps(payload) -> str:
    return json.dumps(normalize(payload), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def column_pattern(table: str, column: str) -> re.Pattern:
    return re.compile(rf'"{table}"\."{column}"')


@override_settings(PREPTRACK_DATASET_PATH=FIXTURE_DATASET, TIME_ZONE="Asia/Kolkata", PREPTRACK_PAYMENTS=None)
class SnapshotTests(ScopedTestCase):
    """Local single-learner mode against the committed demo plan and the small e2e dataset."""

    def setUp(self):
        patcher = mock.patch("planner.services.clock.today", return_value=FIXED_TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)
        planning.seed_demo(FIXED_TODAY)
        self.client = Client(enforce_csrf_checks=True)
        # Warm-up: the first request in a process also checks the shared curriculum version.
        self.assertEqual(self.client.get("/api/meta/").status_code, 200)

    def fetch(self, url: str):
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.content[:300])
        return response.json(), [q["sql"] for q in ctx.captured_queries]

    # ------------------------------------------------------------------ responses

    def test_responses_match_snapshots(self):
        SNAPSHOT_DIR.mkdir(exist_ok=True)
        for name, url in ENDPOINTS.items():
            with self.subTest(endpoint=url):
                payload, _ = self.fetch(url)
                actual = dumps(payload)
                path = SNAPSHOT_DIR / f"{name}.json"
                if UPDATE or not path.exists():
                    path.write_text(actual, encoding="utf-8")
                    if not UPDATE:
                        self.fail(f"Wrote a new snapshot {path.name}; commit it and rerun.")
                    continue
                expected = path.read_text(encoding="utf-8")
                if actual != expected:
                    diff = difflib.unified_diff(
                        expected.splitlines(), actual.splitlines(), f"snapshots/{path.name}", "response", lineterm="", n=2
                    )
                    lines = list(diff)
                    shown = "\n".join(lines[:80]) + ("\n…" if len(lines) > 80 else "")
                    self.fail(f"{url} changed. Rerun with PREPTRACK_UPDATE_SNAPSHOTS=1 if this is intended.\n{shown}")

    def test_today_matches_the_dashboard(self):
        """The top bar's small endpoint and the dashboard describe today identically, before and
        after a task is completed and after the day's budget is extended."""
        token = self.client.get("/api/meta/").json()["csrf_token"]

        def check():
            today, _ = self.fetch("/api/today/")
            dashboard, _ = self.fetch("/api/dashboard/")
            expected = {**dashboard["today_summary"], "streak_days": dashboard["study"]["streak_days"], "today": dashboard["today"]}
            self.assertEqual(today, expected)
            self.assertLess(len(json.dumps(today)), 400)

        check()
        pending = next(t for t in self.client.get("/api/dashboard/").json()["today_tasks"] if t["status"] == "pending")
        done = self.client.post(f"/api/tasks/{pending['id']}/complete/", "{}", content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(done.status_code, 200, done.content[:200])
        check()
        extended = self.client.post("/api/today/extend/", json.dumps({"extra_minutes": 60, "pull": True}),
                                    content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(extended.status_code, 200, extended.content[:200])
        check()

    # ------------------------------------------------------------------ SQL

    def test_print_query_report(self):
        """Diagnostic: PREPTRACK_PRINT_QUERIES=1 prints statements and the size of the rows the
        database returned per endpoint (a proxy for Supabase egress; the sum of every value's
        text length). PREPTRACK_PRINT_QUERIES_SQL=1 also lists the statements."""
        if os.environ.get("PREPTRACK_PRINT_QUERIES") != "1":
            self.skipTest("set PREPTRACK_PRINT_QUERIES=1 to print the per-endpoint query report")
        print()
        for name, url in ENDPOINTS.items():
            _, sql = self.fetch(url)
            returned = 0
            with connection.cursor() as cursor:
                for statement in sql:
                    if not statement.upper().startswith("SELECT"):
                        continue
                    try:
                        cursor.execute(statement)
                        returned += sum(len(str(value)) for row in cursor.fetchall() for value in row if value is not None)
                    except Exception as exc:  # noqa: BLE001 - diagnostic only; the captured text may not re-run
                        print(f"   (could not re-run a statement: {exc}) {statement[:120]}")
            print(f"{name:14s} {len(sql):3d} queries  {returned / 1024:8.1f} KB returned")
            if os.environ.get("PREPTRACK_PRINT_QUERIES_SQL") == "1":
                for i, statement in enumerate(sql, 1):
                    print(f"   {i:2d}. {statement[:220]}")

    def test_steady_state_requests_take_no_lock_or_transaction(self):
        """Once today's close has run, a page view must not open a transaction or lock the plan row."""
        for url in ("/api/meta/", "/api/dashboard/", f"/api/day/{FIXED_TODAY.isoformat()}/"):
            with self.subTest(endpoint=url):
                _, sql = self.fetch(url)
                locking = [s for s in sql if "FOR UPDATE" in s.upper() or s.upper().startswith(("SAVEPOINT", "RELEASE SAVEPOINT", "BEGIN"))]
                self.assertEqual(locking, [], f"{url} opened a transaction or row lock on a steady-state request")
                plan_loads = [s for s in sql if '"planner_plansettings"' in s]
                self.assertLessEqual(len(plan_loads), 2, f"{url} loaded the plan row {len(plan_loads)} times")

    def test_query_budgets(self):
        for name, budget in BUDGETS.items():
            url = ENDPOINTS[name]
            with self.subTest(endpoint=url):
                _, sql = self.fetch(url)
                listing = "\n".join(f"  {i + 1:2d}. {s[:160]}" for i, s in enumerate(sql))
                self.assertLessEqual(len(sql), budget, f"{url} ran {len(sql)} queries (budget {budget}):\n{listing}")

    def test_heavy_columns_are_not_fetched(self):
        for name, rules in FORBIDDEN_COLUMNS.items():
            url = ENDPOINTS[name]
            _, sql = self.fetch(url)
            for rule in rules:
                with self.subTest(endpoint=url, columns=[c for _, c in rule["columns"]]):
                    patterns = [column_pattern(table, column) for table, column in rule["columns"]]
                    offenders = [s for s in sql if any(p.search(s) for p in patterns)]
                    self.assertLessEqual(
                        len(offenders), rule["allowed"],
                        f"{url} fetched heavy columns in {len(offenders)} queries (allowed {rule['allowed']}):\n"
                        + "\n".join(f"  {s[:200]}" for s in offenders),
                    )
