"""Short feedback notes are stored with the learner who sent them."""
import json

from django.test import Client

from planner.models import Feedback
from planner.services import clock, planning
from planner.tests.base import ScopedTestCase


class FeedbackTests(ScopedTestCase):
    def setUp(self):
        planning.start_fresh(clock.today())
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get("/api/meta/").json()["csrf_token"]

    def post(self, data, **extra):
        return self.client.post("/api/feedback/", json.dumps(data), content_type="application/json", HTTP_X_CSRFTOKEN=self.token, **extra)

    def test_feedback_is_stored_and_limited_to_50_characters(self):
        response = self.post({"message": "  Quiz   timer keeps running  ", "page": "/assessments/3"})
        self.assertEqual(response.status_code, 201, response.content)
        self.assertIn("Thanks for your feedback", response.json()["detail"])
        entry = Feedback.objects.get()
        self.assertEqual((entry.message, entry.page, entry.user.username), ("Quiz timer keeps running", "/assessments/3", "local"))
        self.assertEqual(self.post({"message": "x" * 51}).status_code, 400)
        self.assertEqual(self.post({"message": "ok"}).status_code, 400, "too short")
        self.assertEqual(self.post({"message": "x" * 50}).status_code, 201)
        self.assertEqual(Feedback.objects.count(), 2)
        no_token = self.client.post("/api/feedback/", json.dumps({"message": "no csrf token"}), content_type="application/json")
        self.assertEqual(no_token.status_code, 403, "writes still need the CSRF token")
        self.assertEqual(Feedback.objects.count(), 2)
