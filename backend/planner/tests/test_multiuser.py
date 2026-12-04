"""Multi-user mode: verified Supabase sign-in, one private plan per learner, onboarding."""
import os
import subprocess
import sys
import time
import uuid
from datetime import timedelta
from unittest.mock import patch

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, override_settings

from planner import tenancy
from planner.middleware import content_security_policy
from planner.models import AssessmentAttempt, PlanSettings, PracticeRecord, Task
from planner.services import clock
from planner.tests.base import SUPABASE, MemberClient, ScopedTestCase, token_for


@override_settings(**SUPABASE)
class SignInTests(ScopedTestCase):
    def assertRefused(self, token, path="/api/meta/"):
        response = Client(HTTP_AUTHORIZATION=f"Bearer {token}").get(path)
        self.assertEqual(response.status_code, 401, response.content[:200])

    @override_settings(PREPTRACK_PAYMENTS="2020-01-01")  # so /api/billing/ exists
    def test_every_data_endpoint_needs_a_valid_token(self):
        anonymous = Client()
        for path in ("/api/meta/", "/api/dashboard/", "/api/tasks/", "/api/practice/", "/api/billing/", "/api/settings/"):
            with self.subTest(path=path):
                response = anonymous.get(path)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response["WWW-Authenticate"], 'Bearer realm="PrepTrack"')
        self.assertEqual(anonymous.post("/api/onboarding/", '{"stack":"java"}', content_type="application/json").status_code, 401)
        self.assertFalse(PlanSettings.unscoped.exists())

    def test_forged_expired_or_foreign_tokens_are_refused(self):
        now = int(time.time())
        self.assertRefused(token_for(secret="some-other-secret-of-sufficient-length"))
        self.assertRefused(token_for(lifetime=-120))
        self.assertRefused(token_for(aud="anon"))
        self.assertRefused(token_for(iss="https://attacker.example/auth/v1"))
        self.assertRefused(token_for(role="anon"))
        self.assertRefused(token_for(is_anonymous=True))
        self.assertRefused(token_for(subject="not-a-uuid"))
        unsigned = jwt.encode({"sub": str(uuid.uuid4()), "aud": "authenticated", "role": "authenticated",
                               "iss": SUPABASE["SUPABASE_URL"] + "/auth/v1", "exp": now + 600}, key=None, algorithm="none")
        self.assertRefused(unsigned)
        self.assertRefused("not.a.jwt")
        no_exp = jwt.encode({"sub": str(uuid.uuid4()), "aud": "authenticated", "role": "authenticated",
                             "iss": SUPABASE["SUPABASE_URL"] + "/auth/v1"}, SUPABASE["SUPABASE_JWT_SECRET"], algorithm="HS256")
        self.assertRefused(no_exp)
        self.assertEqual(Client(HTTP_AUTHORIZATION="Basic abc").get("/api/meta/").status_code, 401)
        self.assertFalse(get_user_model().objects.exists(), "refused tokens never create accounts")

    def test_asymmetric_tokens_are_checked_against_the_project_keys(self):
        from cryptography.hazmat.primitives.asymmetric import ec

        private = ec.generate_private_key(ec.SECP256R1())
        claims = {"sub": str(uuid.uuid4()), "aud": "authenticated", "role": "authenticated", "email": "es@example.com",
                  "iss": SUPABASE["SUPABASE_URL"] + "/auth/v1", "exp": int(time.time()) + 600}
        token = jwt.encode(claims, private, algorithm="ES256", headers={"kid": "k1"})

        class Keys:
            def get_signing_key_from_jwt(self, value):
                return jwt.PyJWK.from_dict({**jwt.algorithms.ECAlgorithm.to_jwk(private.public_key(), as_dict=True), "kid": "k1", "alg": "ES256"})

        with patch("planner.auth._jwks", return_value=Keys()) as jwks:
            self.assertEqual(Client(HTTP_AUTHORIZATION=f"Bearer {token}").get("/api/meta/").status_code, 200)
            jwks.assert_called_with(SUPABASE["SUPABASE_URL"] + "/auth/v1/.well-known/jwks.json")
            other = jwt.encode(claims, ec.generate_private_key(ec.SECP256R1()), algorithm="ES256", headers={"kid": "k1"})
            self.assertRefused(other)

    def test_auth_config_is_public_and_holds_only_public_values(self):
        data = Client().get("/api/auth/config/").json()
        self.assertEqual(data, {"mode": "supabase", "supabase_url": SUPABASE["SUPABASE_URL"], "supabase_anon_key": "public-anon-key", "login_domain": "users.preptrack.invalid"})
        self.assertNotIn(SUPABASE["SUPABASE_JWT_SECRET"], str(data))

    def test_csp_keeps_the_browser_on_this_origin(self):
        """Sign-in goes through the same-origin relay, so even hosted mode never allows supabase.co."""
        policy = Client().get("/api/auth/config/")["Content-Security-Policy"]
        self.assertIn("connect-src 'self';", policy)
        self.assertNotIn("supabase", policy)
        self.assertNotIn("razorpay", policy)
        self.assertEqual(content_security_policy(), policy)


@override_settings(**SUPABASE)
class LearnerIsolationTests(ScopedTestCase):
    def setUp(self):
        self.alice = MemberClient(token_for(email="alice@example.com"))
        self.bob = MemberClient(token_for(email="bob@example.com"))

    def onboard(self, client, stack):
        response = client.send("post", "/api/onboarding/", {"stack": stack, "timezone": "Asia/Kolkata", "display_name": "Learner"})
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def test_onboarding_picks_the_stack_once(self):
        meta = self.alice.get("/api/meta/").json()
        self.assertTrue(meta["needs_onboarding"])
        self.assertEqual((meta["account"]["email"], meta["account"]["mode"]), ("alice@example.com", "supabase"))
        self.assertNotIn("csrf_token", meta)
        blocked = self.alice.get("/api/dashboard/")
        self.assertEqual((blocked.status_code, blocked.json()["code"]), (409, "onboarding_required"))
        created = self.onboard(self.alice, "java")
        self.assertEqual((created["stack"], created["optional_stack"], created["timezone"]), ("java", "python", "Asia/Kolkata"))
        again = self.alice.send("post", "/api/onboarding/", {"stack": "python"})
        self.assertEqual(again.status_code, 409)
        locked = self.alice.send("patch", "/api/settings/", {"stack": "python"})
        self.assertEqual(locked.status_code, 400)
        self.assertEqual(self.alice.get("/api/settings/").json()["stack"], "java")
        meta = self.alice.get("/api/meta/").json()
        self.assertFalse(meta["needs_onboarding"])
        self.assertEqual((meta["plan"]["stack"], [t["slug"] for t in meta["optional_tracks"]]), ("java", ["python"]))
        self.assertNotIn("python", [t["slug"] for t in meta["tracks"]])
        self.assertEqual(self.alice.send("post", "/api/onboarding/", {"stack": "ruby"}).status_code, 400)

    def test_starting_fresh_is_the_way_to_switch_stacks(self):
        self.onboard(self.alice, "python")
        task = Task.unscoped.filter(plan__user__email="alice@example.com", is_optional=False).first()
        self.alice.send("post", f"/api/tasks/{task.id}/complete/")
        switched = self.alice.send("post", "/api/settings/reset/", {"mode": "fresh", "confirm": "RESET", "stack": "java"})
        self.assertEqual(switched.status_code, 200, switched.content)
        self.assertEqual(switched.json()["stack"], "java")
        plan = PlanSettings.unscoped.get(user__email="alice@example.com")
        self.assertEqual(plan.timezone, "Asia/Kolkata", "starting fresh keeps the learner's time zone")
        self.assertFalse(Task.unscoped.filter(plan=plan, status=Task.Status.COMPLETED).exists(), "a new journey starts from zero")
        self.assertTrue(Task.unscoped.filter(plan=plan, is_optional=True, track__slug="python").exists())

    def test_learners_never_see_each_others_data(self):
        self.onboard(self.alice, "python")
        self.onboard(self.bob, "java")
        alice_plan = PlanSettings.unscoped.get(user__email="alice@example.com")
        bob_plan = PlanSettings.unscoped.get(user__email="bob@example.com")
        bob_task = Task.unscoped.filter(plan=bob_plan, is_optional=False).first()
        bob_optional = Task.unscoped.filter(plan=bob_plan, is_optional=True).first()
        for path in (f"/api/tasks/{bob_task.id}/", f"/api/tasks/{bob_optional.id}/"):
            self.assertEqual(self.alice.get(path).status_code, 404)
        for action in ("complete", "reopen", "skip", "move"):
            with self.subTest(action=action):
                body = {"date": (clock.today() + timedelta(days=2)).isoformat()} if action == "move" else {}
                self.assertEqual(self.alice.send("post", f"/api/tasks/{bob_task.id}/{action}/", body).status_code, 404)
        self.assertEqual(self.alice.send("patch", f"/api/tasks/{bob_task.id}/", {"notes": "mine now"}).status_code, 404)
        self.assertEqual(self.alice.send("delete", f"/api/tasks/{bob_task.id}/").status_code, 404)
        bob_task.refresh_from_db()
        self.assertEqual((bob_task.status, bob_task.notes), ("pending", ""))
        alice_ids = {t["id"] for t in self.alice.get("/api/tasks/").json()}
        self.assertFalse(alice_ids & set(Task.unscoped.filter(plan=bob_plan).values_list("id", flat=True)))
        self.assertTrue(alice_ids <= set(Task.unscoped.filter(plan=alice_plan).values_list("id", flat=True)))
        # Quiz attempts and practice notes are private too.
        quiz = self.bob.get("/api/assessments/1/").json()
        attempt = self.bob.send("post", "/api/assessments/1/submit/", {"answers": {str(quiz["questions"][0]["id"]): 0}}).json()
        self.assertEqual(self.alice.get(f"/api/attempts/{attempt['id']}/").status_code, 404)
        self.assertEqual(self.alice.get("/api/assessments/1/").json()["attempts"], [])
        self.bob.send("patch", "/api/practice/pair-sum/", {"solved": True, "solution": "bob's notes"})
        alice_bank = self.alice.get("/api/practice/?q=pair").json()
        self.assertTrue(all(not item["solved"] and item["solution"] == "" for item in alice_bank["items"]))
        self.assertEqual(PracticeRecord.unscoped.filter(plan=alice_plan).count(), 0)
        self.assertEqual(AssessmentAttempt.unscoped.filter(assessment__plan=alice_plan).count(), 0)
        self.assertEqual(self.alice.get("/api/dashboard/").status_code, 200)
        self.assertEqual(self.bob.get("/api/roadmap/").json()["plan"]["stack"], "java")

    def test_scope_never_outlives_a_request(self):
        self.onboard(self.alice, "python")
        self.assertIsNone(tenancy.user_id())
        self.assertFalse(tenancy.has_plan())
        with self.assertRaises(tenancy.NoPlan):
            list(Task.objects.all())


class LocalModeTests(ScopedTestCase):
    def test_local_mode_keeps_the_single_learner_and_csrf(self):
        meta = Client().get("/api/meta/").json()
        self.assertEqual(meta["account"]["mode"], "local")
        self.assertTrue(meta["needs_onboarding"])
        self.assertTrue(meta["csrf_token"])
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/meta/").json()["csrf_token"]
        self.assertEqual(client.post("/api/onboarding/", '{"stack":"java"}', content_type="application/json").status_code, 403)
        response = client.post("/api/onboarding/", '{"stack":"java"}', content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(PlanSettings.unscoped.get().user.username, "local")
        self.assertEqual(Client().get("/api/auth/config/").json(), {"mode": "local", "supabase_url": None, "supabase_anon_key": None, "login_domain": None})

    def test_local_mode_refuses_to_serve_other_hosts(self):
        env = {**os.environ, "PREPTRACK_ALLOWED_HOSTS": "preptrack.example.com", "DJANGO_SETTINGS_MODULE": "preptrack.settings"}
        env.pop("SUPABASE_URL", None)
        result = subprocess.run([sys.executable, "-c", "import django; django.setup()"], cwd=settings.BASE_DIR, env=env,
                                capture_output=True, text=True, timeout=60)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Local mode only serves 127.0.0.1/localhost", result.stderr)
        hosted = {**env, "SUPABASE_URL": "https://project.supabase.co", "SUPABASE_ANON_KEY": "anon", "DJANGO_SECRET_KEY": "x" * 50}
        ok = subprocess.run([sys.executable, "-c", "import django; django.setup(); from django.conf import settings; print(settings.PREPTRACK_AUTH)"],
                            cwd=settings.BASE_DIR, env=hosted, capture_output=True, text=True, timeout=60)
        self.assertEqual(ok.stdout.strip(), "supabase", ok.stderr)
        bad = subprocess.run([sys.executable, "-c", "import django; django.setup()"], cwd=settings.BASE_DIR,
                             env={**hosted, "SUPABASE_URL": "http://project.supabase.co"}, capture_output=True, text=True, timeout=60)
        self.assertIn("SUPABASE_URL must look like https://", bad.stderr)

    def test_database_url_requires_tls_and_finds_the_bundled_ca(self):
        script = ("import django; django.setup(); from django.conf import settings as s; o = s.DATABASES['default']['OPTIONS']; "
                  "print(s.DATABASES['default']['ENGINE'], s.DATABASES['default']['USER'], o['sslmode'], o['sslrootcert'])")
        base = {**os.environ, "DJANGO_SETTINGS_MODULE": "preptrack.settings"}
        base.pop("SUPABASE_URL", None)
        url = ("postgresql://preptrack_app.ref:secret@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
               "?sslmode=verify-full&sslrootcert=preptrack/certs/supabase-root-2021-ca.crt")
        ok = subprocess.run([sys.executable, "-c", script], cwd=settings.BASE_DIR, env={**base, "DATABASE_URL": url},
                            capture_output=True, text=True, timeout=60)
        engine, user, mode, ca = ok.stdout.split()
        self.assertEqual((engine, user, mode), ("django.db.backends.postgresql", "preptrack_app.ref", "verify-full"))
        self.assertEqual(ca, str(settings.BASE_DIR / "preptrack" / "certs" / "supabase-root-2021-ca.crt"))
        self.assertTrue(os.path.isfile(ca), "the Supabase root CA ships with the app")
        plain = subprocess.run([sys.executable, "-c", script], cwd=settings.BASE_DIR,
                               env={**base, "DATABASE_URL": url.split("?")[0] + "?sslmode=disable"}, capture_output=True, text=True, timeout=60)
        self.assertIn("must use sslmode=require", plain.stderr)
