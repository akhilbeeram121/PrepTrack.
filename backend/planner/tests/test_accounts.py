"""Username accounts, security-question resets and the 7-day trial. Supabase Auth is faked."""
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, override_settings
from django.utils import timezone

from planner.models import Account, Subscription
from planner.services import supabase_admin
from planner.tests.base import SUPABASE, MemberClient, ScopedTestCase, token_for

HOSTED = {**SUPABASE, "SUPABASE_SECRET_KEY": "sb_secret_test"}


class FakeSupabase:
    def __init__(self):
        self.users: dict[str, dict] = {}

    def create_user(self, username, password):
        if any(u["username"] == username for u in self.users.values()):
            raise supabase_admin.AuthAdminError("That username is taken.", 409, "username_taken")
        uid = str(uuid.uuid4())
        self.users[uid] = {"username": username, "password": password}
        return uid

    def set_password(self, uid, password):
        self.users[uid]["password"] = password

    def delete_user(self, uid):
        self.users.pop(uid, None)

    def password_ok(self, username, password):
        return any(u["username"] == username and u["password"] == password for u in self.users.values())


@override_settings(**HOSTED)
class AccountTests(ScopedTestCase):
    def setUp(self):
        self.fake = FakeSupabase()
        for name in ("create_user", "set_password", "delete_user", "password_ok"):
            patcher = patch.object(supabase_admin, name, getattr(self.fake, name))
            patcher.start()
            self.addCleanup(patcher.stop)
        self.client = Client()

    def post(self, path, data, client=None):
        return (client or self.client).post(path, data, content_type="application/json")

    def signup(self, username="learner_1", password="correct horse", answer="Blue Elephant"):
        return self.post("/api/auth/signup/", {"username": username, "password": password,
                                               "security_question": "What was my first pet called?", "security_answer": answer})

    def member(self, username="learner_1"):
        uid = next(uid for uid, u in self.fake.users.items() if u["username"] == username)
        return MemberClient(token_for(subject=uid, email=supabase_admin.login_email(username)))

    def test_signup_creates_a_username_account_with_a_hashed_answer(self):
        response = self.signup(username="Learner_1")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["login_email"], "learner_1@users.preptrack.invalid")
        account = Account.objects.get()
        self.assertEqual(account.username, "learner_1")
        self.assertNotIn("elephant", account.security_answer.lower(), "answers are stored hashed")
        self.assertEqual(self.signup().status_code, 409, "usernames are unique")
        for bad in ({"username": "ab"}, {"username": "has space"}, {"password": "short"}, {"security_answer": " "}):
            with self.subTest(bad=bad):
                body = {"username": "other_user", "password": "long enough pw", "security_question": "What was my first pet?",
                        "security_answer": "Rex", **bad}
                self.assertEqual(self.post("/api/auth/signup/", body).status_code, 400)
        meta = self.member().get("/api/meta/").json()
        self.assertEqual((meta["account"]["username"], meta["account"]["email"]), ("learner_1", None))
        with override_settings(PREPTRACK_PAYMENTS=None):
            meta = self.member().get("/api/meta/").json()
            self.assertEqual(meta["account"]["access"]["status"], "free", "Pro is switched off: no trial anywhere")
        with override_settings(PREPTRACK_PAYMENTS="2020-01-01"):
            meta = self.member().get("/api/meta/").json()
            self.assertEqual(meta["account"]["access"]["status"], "trial")
            self.assertEqual(meta["account"]["access"]["days_left"], 7)
        config = Client().get("/api/auth/config/").json()
        self.assertEqual(config["login_domain"], "users.preptrack.invalid")

    def test_forgot_password_with_the_security_question(self):
        self.signup()
        question = self.post("/api/auth/recovery/question/", {"username": "learner_1"}).json()
        self.assertEqual(question["security_question"], "What was my first pet called?")
        self.assertEqual(self.post("/api/auth/recovery/question/", {"username": "nobody_here"}).status_code, 404)
        wrong = self.post("/api/auth/recovery/reset/", {"username": "learner_1", "security_answer": "red", "new_password": "a brand new pw"})
        self.assertEqual(wrong.status_code, 400)
        self.assertTrue(self.fake.password_ok("learner_1", "correct horse"), "a wrong answer changes nothing")
        ok = self.post("/api/auth/recovery/reset/", {"username": "learner_1", "security_answer": "  blue   ELEPHANT ", "new_password": "a brand new pw"})
        self.assertEqual(ok.status_code, 200, ok.content)
        self.assertTrue(self.fake.password_ok("learner_1", "a brand new pw"))

    def test_repeated_wrong_answers_lock_resets(self):
        self.signup()
        for _ in range(5):
            self.post("/api/auth/recovery/reset/", {"username": "learner_1", "security_answer": "nope", "new_password": "a brand new pw"})
        locked = self.post("/api/auth/recovery/reset/", {"username": "learner_1", "security_answer": "blue elephant", "new_password": "a brand new pw"})
        self.assertEqual(locked.status_code, 429)
        self.assertTrue(self.fake.password_ok("learner_1", "correct horse"), "even the right answer waits out the lock")
        Account.objects.update(locked_until=timezone.now() - timedelta(seconds=1))
        ok = self.post("/api/auth/recovery/reset/", {"username": "learner_1", "security_answer": "blue elephant", "new_password": "a brand new pw"})
        self.assertEqual(ok.status_code, 200)

    def test_changing_the_question_needs_the_current_password(self):
        self.signup()
        member = self.member()
        self.assertEqual(member.get("/api/account/security/").json()["security_question"], "What was my first pet called?")
        body = {"current_password": "wrong", "security_question": "Where did I grow up?", "security_answer": "Hyderabad"}
        self.assertEqual(member.send("patch", "/api/account/security/", body).status_code, 400)
        body["current_password"] = "correct horse"
        self.assertEqual(member.send("patch", "/api/account/security/", body).status_code, 200)
        reset = self.post("/api/auth/recovery/reset/", {"username": "learner_1", "security_answer": "hyderabad", "new_password": "a brand new pw"})
        self.assertEqual(reset.status_code, 200)
        self.assertEqual(Client().patch("/api/account/security/", "{}", content_type="application/json").status_code, 401)

    def test_pro_switch_off_means_everything_is_free_and_payments_do_not_exist(self):
        self.signup()
        member = self.member()
        self.assertEqual(member.send("post", "/api/onboarding/", {"stack": "python"}).status_code, 201)
        user = get_user_model().objects.get()
        get_user_model().objects.filter(pk=user.pk).update(date_joined=timezone.now() - timedelta(days=400))
        Subscription.objects.create(user=user, plan_code="yearly", current_period_end=timezone.now() + timedelta(days=365))
        with override_settings(PREPTRACK_PAYMENTS=None, RAZORPAY_KEY_ID="rzp_test_x", RAZORPAY_KEY_SECRET="s", RAZORPAY_WEBHOOK_SECRET="w"):
            account = member.get("/api/meta/").json()["account"]
            self.assertEqual(account["access"], {"status": "free", "trial_days": 7, "trial_ends_at": None, "days_left": None,
                                                 "enforced": False, "locked": False})
            self.assertNotIn("pro", account, "nobody is told about Pro")
            for path in ("/api/progress/", "/api/schedule/", "/api/assessments/", "/api/practice/", f"/api/day/{timezone.localdate()}/"):
                with self.subTest(path=path):
                    self.assertEqual(member.get(path).status_code, 200)
            self.assertEqual(member.get("/api/billing/").status_code, 404)
            self.assertEqual(member.send("post", "/api/billing/order/", {"plan": "monthly"}).status_code, 404)
            self.assertEqual(member.send("post", "/api/billing/verify/", {}).status_code, 404)
            self.assertEqual(Client().post("/api/billing/webhook/", b"{}", content_type="application/json").status_code, 404)
            self.assertNotIn("razorpay", member.get("/api/meta/")["Content-Security-Policy"])

    def test_trial_then_paywall_when_pro_is_on(self):
        self.signup()
        member = self.member()
        self.assertEqual(member.send("post", "/api/onboarding/", {"stack": "python"}).status_code, 201)
        user = get_user_model().objects.get()
        get_user_model().objects.filter(pk=user.pk).update(date_joined=timezone.now() - timedelta(days=8))
        with override_settings(PREPTRACK_PAYMENTS="2020-01-01"):
            # Not enforced until Razorpay works: an expired trial keeps everything open.
            access = member.get("/api/meta/").json()["account"]["access"]
            self.assertEqual((access["status"], access["enforced"], access["locked"]), ("expired", False, False))
            self.assertEqual(member.get("/api/progress/").status_code, 200)
            self.assertEqual(member.get("/api/billing/").status_code, 200)
            with override_settings(RAZORPAY_KEY_ID="rzp_test_x", RAZORPAY_KEY_SECRET="s"):
                self.assertTrue(member.get("/api/meta/").json()["account"]["access"]["locked"], "locked once checkout works")
                for path in ("/api/progress/", "/api/schedule/", "/api/assessments/", "/api/practice/", f"/api/day/{timezone.localdate()}/"):
                    with self.subTest(path=path):
                        self.assertEqual(member.get(path).status_code, 402)
                self.assertEqual(member.send("post", "/api/tutor/ask/", {"question": "heaps"}).status_code, 402)
                for path in ("/api/meta/", "/api/dashboard/", "/api/roadmap/", "/api/settings/", "/api/billing/"):
                    with self.subTest(path=path):
                        self.assertEqual(member.get(path).status_code, 200, "the plan and the way to pay stay open")
                Subscription.objects.create(user=user, plan_code="yearly", current_period_end=timezone.now() + timedelta(days=365))
                self.assertEqual(member.get("/api/meta/").json()["account"]["access"]["status"], "pro")
                self.assertEqual(member.get("/api/progress/").status_code, 200)

    def test_learners_who_joined_before_the_launch_get_their_trial_from_launch_day(self):
        self.signup()
        member = self.member()
        self.assertEqual(member.send("post", "/api/onboarding/", {"stack": "python"}).status_code, 201)
        get_user_model().objects.update(date_joined=timezone.now() - timedelta(days=300))
        launch = (timezone.localdate() - timedelta(days=2)).isoformat()
        with override_settings(PREPTRACK_PAYMENTS=launch, RAZORPAY_KEY_ID="rzp_test_x", RAZORPAY_KEY_SECRET="s"):
            access = member.get("/api/meta/").json()["account"]["access"]
            self.assertEqual((access["status"], access["locked"], access["enforced"]), ("trial", False, True))
            self.assertEqual(access["days_left"], 5)
            self.assertEqual(access["trial_ends_at"][:10], (timezone.localdate() + timedelta(days=5)).isoformat())
            self.assertEqual(member.get("/api/progress/").status_code, 200)

    def test_signup_is_off_in_local_mode(self):
        with override_settings(PREPTRACK_AUTH="local", SUPABASE_URL=""):
            self.assertEqual(self.signup().status_code, 404)
            with override_settings(PREPTRACK_PAYMENTS=None):
                self.assertEqual(Client().get("/api/meta/").json()["account"]["access"]["status"], "free")
            with override_settings(PREPTRACK_PAYMENTS="2020-01-01"):
                self.assertEqual(Client().get("/api/meta/").json()["account"]["access"]["status"], "local", "no trial on your own computer")
