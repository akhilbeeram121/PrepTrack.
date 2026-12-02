import json
from datetime import timedelta

from django.test import Client, TestCase

from planner.tests.base import ScopedTestCase

from planner.models import Question, Task
from planner.services import clock, planning


class ApiTestCase(ScopedTestCase):
    def setUp(self):
        self.today = clock.today()
        planning.seed_demo(self.today)
        self.client = Client(enforce_csrf_checks=True)
        meta = self.client.get("/api/meta/")
        self.assertEqual(meta.status_code, 200)
        self.token = meta.json()["csrf_token"]

    def post(self, url, data=None, **extra):
        return self.client.post(url, data=json.dumps(data or {}), content_type="application/json", HTTP_X_CSRFTOKEN=self.token, **extra)

    def test_read_endpoints(self):
        for url in [
            "/api/dashboard/",
            f"/api/day/{self.today.isoformat()}/",
            f"/api/day/{(self.today - timedelta(days=3)).isoformat()}/",
            f"/api/day/{(self.today + timedelta(days=3)).isoformat()}/",
            "/api/schedule/",
            "/api/progress/",
            "/api/roadmap/",
            "/api/assessments/",
            "/api/assessments/1/",
            "/api/assessments/26/",
            "/api/settings/",
            "/api/tasks/?status=pending",
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200, response.content[:300])
        dashboard = self.client.get("/api/dashboard/").json()
        for key in ("completion", "today_summary", "this_week", "tracks", "insights", "counts"):
            self.assertIn(key, dashboard)
        progress = self.client.get("/api/progress/").json()
        self.assertTrue(progress["heatmap"])
        self.assertTrue(progress["weekly"])
        self.assertTrue(progress["topics"])

    def test_state_changes_require_csrf_token(self):
        task = Task.objects.filter(status=Task.Status.PENDING, scheduled_date=self.today).first()
        response = self.client.post(f"/api/tasks/{task.id}/complete/", data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 403)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.PENDING)

    def test_form_posts_are_rejected(self):
        task = Task.objects.filter(status=Task.Status.PENDING, scheduled_date=self.today).first()
        response = self.client.post(f"/api/tasks/{task.id}/complete/", data={"a": "b"}, HTTP_X_CSRFTOKEN=self.token)
        self.assertIn(response.status_code, (403, 415))

    def test_unknown_hosts_are_rejected(self):
        response = self.client.get("/api/meta/", HTTP_HOST="evil.example.com")
        self.assertEqual(response.status_code, 400)

    def test_complete_and_reopen_task(self):
        task = Task.objects.filter(status=Task.Status.PENDING, scheduled_date=self.today).first()
        response = self.post(f"/api/tasks/{task.id}/complete/", {"actual_minutes": 50})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["status"], "completed")
        self.assertEqual(response.json()["actual_minutes"], 50)
        response = self.post(f"/api/tasks/{task.id}/reopen/")
        self.assertEqual(response.json()["status"], "pending")

    def test_extend_today_and_pull(self):
        response = self.post("/api/today/extend/", {"extra_minutes": 60})
        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["capacity"], 240)
        self.assertTrue(body["pulled"])

    def test_move_needs_confirmation_when_today_is_full(self):
        self.post("/api/today/budget/", {"minutes": 0 + sum(Task.objects.filter(status=Task.Status.COMPLETED, completed_on=self.today).values_list("estimated_minutes", flat=True)) + sum(Task.objects.filter(status=Task.Status.PENDING, scheduled_date=self.today).values_list("estimated_minutes", flat=True))})
        future = Task.objects.filter(status=Task.Status.PENDING, scheduled_date__gt=self.today).order_by("scheduled_date", "sequence").first()
        response = self.post(f"/api/tasks/{future.id}/move/", {"date": self.today.isoformat()})
        self.assertEqual(response.status_code, 409)
        self.assertTrue(response.json()["can_extend"])
        response = self.post(f"/api/tasks/{future.id}/move/", {"date": self.today.isoformat(), "extend": True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["scheduled_date"], self.today.isoformat())

    def test_custom_task_lifecycle(self):
        response = self.post("/api/tasks/", {"title": "Mock with a friend", "estimated_minutes": 30, "priority": 2, "track": "interview"})
        self.assertEqual(response.status_code, 201, response.content)
        task_id = response.json()["id"]
        response = self.client.patch(
            f"/api/tasks/{task_id}/", data=json.dumps({"notes": "Focus on graphs"}), content_type="application/json", HTTP_X_CSRFTOKEN=self.token
        )
        self.assertEqual(response.json()["notes"], "Focus on graphs")
        response = self.client.delete(f"/api/tasks/{task_id}/", HTTP_X_CSRFTOKEN=self.token)
        self.assertEqual(response.status_code, 204)

    def test_quiz_submission_returns_results(self):
        week = 4
        quiz = self.client.get(f"/api/assessments/{week}/").json()
        self.assertEqual(quiz["status"], "open")
        answers = {str(q["id"]): 0 for q in quiz["questions"]}
        response = self.post(f"/api/assessments/{week}/submit/", {"answers": answers, "duration_seconds": 600})
        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(len(body["results"]), len(quiz["questions"]))
        self.assertIn("weak_topics", body)
        expected = sum(1 for q in Question.objects.filter(id__in=answers.keys()) if q.answer_index == 0)
        self.assertEqual(body["correct_count"], expected)

    def test_settings_update_and_validation(self):
        response = self.client.patch(
            "/api/settings/", data=json.dumps({"daily_limit_minutes": 150, "display_name": "Asha"}), content_type="application/json", HTTP_X_CSRFTOKEN=self.token
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["daily_limit_minutes"], 150)
        response = self.client.patch(
            "/api/settings/", data=json.dumps({"daily_limit_minutes": 240}), content_type="application/json", HTTP_X_CSRFTOKEN=self.token
        )
        self.assertEqual(response.status_code, 400)

    def test_reset_requires_typed_confirmation(self):
        response = self.post("/api/settings/reset/", {"mode": "fresh", "confirm": "nope"})
        self.assertEqual(response.status_code, 400)
        response = self.post("/api/settings/reset/", {"mode": "fresh", "confirm": "RESET"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Task.objects.filter(status=Task.Status.COMPLETED).count(), 0)
