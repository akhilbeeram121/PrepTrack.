"""Paid plans through Razorpay. Razorpay itself is never contacted: order creation is faked."""
import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch

from django.test import Client, override_settings
from django.utils import timezone

from planner.models import Payment, Subscription
from planner.services import billing
from planner.tests.base import SUPABASE, MemberClient, ScopedTestCase, token_for

KEYS = {"RAZORPAY_KEY_ID": "rzp_test_1234567890", "RAZORPAY_KEY_SECRET": "razorpay-test-secret", "RAZORPAY_WEBHOOK_SECRET": "webhook-secret"}


def signature(order_id: str, payment_id: str, secret: str = KEYS["RAZORPAY_KEY_SECRET"]) -> str:
    return hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()


def event(order_id: str, payment_id: str, amount: int, *, kind: str = "order.paid", currency: str = "INR") -> bytes:
    entity = {"id": payment_id, "order_id": order_id, "amount": amount, "currency": currency, "status": "captured"}
    return json.dumps({"event": kind, "payload": {"payment": {"entity": entity}}}).encode()


@override_settings(**SUPABASE, **KEYS, PREPTRACK_PAYMENTS="2020-01-01")
class BillingTests(ScopedTestCase):
    def setUp(self):
        self.client = MemberClient(token_for(email="payer@example.com"))
        self.orders = 0

    def fake_order(self, method, path, body=None):
        self.orders += 1
        self.assertEqual((method, path), ("POST", "/v1/orders"))
        return {"id": f"order_TEST{self.orders:04d}", "amount": body["amount"], "currency": body["currency"], "status": "created"}

    def order(self, plan="monthly"):
        with patch.object(billing, "_request", side_effect=self.fake_order) as razorpay:
            response = self.client.send("post", "/api/billing/order/", {"plan": plan})
        self.assertEqual(response.status_code, 201, response.content)
        razorpay.assert_called_once()
        return response.json()

    def verify(self, order_id, payment_id, sig=None):
        return self.client.send("post", "/api/billing/verify/", {"razorpay_order_id": order_id, "razorpay_payment_id": payment_id,
                                                                  "razorpay_signature": sig or signature(order_id, payment_id)})

    def webhook(self, body, secret=KEYS["RAZORPAY_WEBHOOK_SECRET"]):
        sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return Client().post("/api/billing/webhook/", body, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE=sig)

    def test_plans_are_77_a_month_and_399_a_year(self):
        data = self.client.get("/api/billing/").json()
        self.assertTrue(data["configured"])
        self.assertFalse(data["refundable"], "strict no-refund policy")
        self.assertEqual([(p["code"], p["amount"], p["days"]) for p in data["plans"]], [("monthly", 7700, 30), ("yearly", 39900, 365)])
        self.assertEqual(data["subscription"], {"active": False, "plan_code": "", "current_period_end": None})
        self.assertNotIn(KEYS["RAZORPAY_KEY_SECRET"], json.dumps(data))

    def test_checkout_order_and_verified_payment_unlock_pro(self):
        order = self.order("yearly")
        self.assertEqual((order["amount"], order["currency"], order["key_id"]), (39900, "INR", KEYS["RAZORPAY_KEY_ID"]))
        self.assertEqual(order["prefill"]["email"], "payer@example.com")
        self.assertIn("non-refundable", order["description"])
        self.assertNotIn(KEYS["RAZORPAY_KEY_SECRET"], json.dumps(order))
        self.assertEqual(self.verify(order["order_id"], "pay_TEST0001", sig="0" * 64).status_code, 400)
        self.assertFalse(Subscription.objects.filter(current_period_end__isnull=False).exists())
        done = self.verify(order["order_id"], "pay_TEST0001")
        self.assertEqual(done.status_code, 200, done.content)
        self.assertTrue(done.json()["subscription"]["active"])
        sub = Subscription.objects.get()
        self.assertAlmostEqual((sub.current_period_end - timezone.now()).days, 364, delta=1)
        self.assertEqual(self.client.get("/api/meta/").json()["account"]["access"]["status"], "pro")
        # Replaying the same success (or its webhook) never adds more time.
        end = sub.current_period_end
        self.assertEqual(self.verify(order["order_id"], "pay_TEST0001").status_code, 200)
        self.assertEqual(self.webhook(event(order["order_id"], "pay_TEST0001", 39900)).status_code, 200)
        sub.refresh_from_db()
        self.assertEqual(sub.current_period_end, end)
        self.assertEqual(Payment.objects.get(order_id=order["order_id"]).status, "paid")

    def test_renewal_extends_from_the_current_end(self):
        first = self.order("monthly")
        self.verify(first["order_id"], "pay_A0000001")
        end = Subscription.objects.get().current_period_end
        second = self.order("monthly")
        self.verify(second["order_id"], "pay_A0000002")
        self.assertEqual(Subscription.objects.get().current_period_end, end + timedelta(days=30))

    def test_another_learners_order_cannot_be_claimed(self):
        order = self.order()
        thief = MemberClient(token_for(email="thief@example.com"))
        response = thief.send("post", "/api/billing/verify/", {"razorpay_order_id": order["order_id"], "razorpay_payment_id": "pay_X0000001",
                                                               "razorpay_signature": signature(order["order_id"], "pay_X0000001")})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(thief.get("/api/billing/").json()["subscription"]["active"])

    def test_webhook_is_verified_and_checks_the_price(self):
        order = self.order("monthly")
        body = event(order["order_id"], "pay_W0000001", 7700)
        self.assertEqual(self.webhook(body, secret="wrong").status_code, 400)
        self.assertEqual(Client().post("/api/billing/webhook/", body, content_type="application/json").status_code, 400)
        cheap = self.webhook(event(order["order_id"], "pay_W0000001", 100))
        self.assertEqual((cheap.status_code, cheap.json()["activated"]), (200, False))
        other = self.webhook(event(order["order_id"], "pay_W0000001", 7700, kind="payment.failed"))
        self.assertFalse(other.json()["activated"])
        self.assertFalse(Subscription.objects.filter(current_period_end__isnull=False).exists())
        paid = self.webhook(body)
        self.assertEqual((paid.status_code, paid.json()["activated"]), (200, True))
        self.assertTrue(self.client.get("/api/billing/").json()["subscription"]["active"])
        self.assertEqual(Client().get("/api/billing/webhook/").status_code, 405)

    def test_checkout_is_disabled_until_razorpay_is_configured(self):
        with override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="", RAZORPAY_WEBHOOK_SECRET=""):
            self.assertFalse(self.client.get("/api/billing/").json()["configured"])
            with patch.object(billing, "_request") as razorpay:
                self.assertEqual(self.client.send("post", "/api/billing/order/", {"plan": "monthly"}).status_code, 503)
                razorpay.assert_not_called()
            self.assertEqual(self.webhook(b"{}", secret="").status_code, 503)
        self.assertEqual(self.client.send("post", "/api/billing/order/", {"plan": "lifetime"}).status_code, 400)
        self.assertEqual(Client().post("/api/billing/order/", "{}", content_type="application/json").status_code, 401)

    def test_csp_allows_razorpay_checkout_only_when_it_can_happen(self):
        policy = self.client.get("/api/billing/")["Content-Security-Policy"]
        self.assertIn("script-src 'self' https://checkout.razorpay.com", policy)
        self.assertIn("frame-src https://api.razorpay.com https://checkout.razorpay.com", policy)
        with override_settings(RAZORPAY_KEY_ID=""):
            self.assertNotIn("razorpay", self.client.get("/api/billing/")["Content-Security-Policy"])
        with override_settings(PREPTRACK_PAYMENTS=None):
            self.assertNotIn("razorpay", self.client.get("/api/meta/")["Content-Security-Policy"])
