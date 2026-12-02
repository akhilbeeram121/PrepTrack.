"""Paid plans through Razorpay Orders (₹77 for a month, ₹399 for a year).

Payments are one-time per period and final: PrepTrack has a strict no-refund policy and
issues no GST invoices.

Flow: the server creates an order for a fixed plan price, the browser opens Razorpay
Checkout for that order, and the server verifies the signed result before extending
the learner's access. A webhook (``order.paid`` / ``payment.captured``) is a second,
independent path to the same idempotent activation, so a closed tab never loses a payment.
Keys come from the environment only and never reach the browser, except the public key ID.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
from datetime import timedelta
from http.client import HTTPException, HTTPSConnection

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ..models import Payment, Subscription
from . import https

API_HOST = "api.razorpay.com"
CURRENCY = "INR"
PLANS = {
    "monthly": {"code": "monthly", "label": "Monthly", "amount": 7700, "days": 30, "price": "₹77", "period": "month"},
    "yearly": {"code": "yearly", "label": "Yearly", "amount": 39900, "days": 365, "price": "₹399", "period": "year"},
}
_ID = re.compile(r"[A-Za-z0-9_]{1,64}")
_SIGNATURE = re.compile(r"[0-9a-f]{64}")
_MAX_RESPONSE = 256 * 1024


class BillingError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def configured() -> bool:
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def is_pro(user) -> bool:
    if user is None or not getattr(user, "pk", None):
        return False
    sub = Subscription.objects.filter(user=user).first()
    return bool(sub and sub.is_active)


def _subscription_dict(user) -> dict:
    sub = Subscription.objects.filter(user=user).first()
    active = bool(sub and sub.is_active)
    return {
        "active": active,
        "plan_code": sub.plan_code if sub else "",
        "current_period_end": sub.current_period_end if sub else None,
    }


def overview(user) -> dict:
    payments = Payment.objects.filter(user=user, status=Payment.Status.PAID)[:10]
    return {
        "configured": configured(),
        "currency": CURRENCY,
        "refundable": False,
        "plans": list(PLANS.values()),
        "subscription": _subscription_dict(user),
        "payments": [
            {"plan_code": p.plan_code, "amount": p.amount, "currency": p.currency, "paid_at": p.paid_at,
             "period_end": p.period_end, "payment_id": p.payment_id}
            for p in payments
        ],
    }


def _request(method: str, path: str, body: dict | None = None) -> dict:
    token = base64.b64encode(f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}".encode()).decode()
    headers = {"Authorization": f"Basic {token}", "Accept": "application/json", "User-Agent": "PrepTrack/1.0"}
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    # Fixed host over verified TLS; http.client never follows redirects.
    conn = HTTPSConnection(API_HOST, 443, timeout=15, context=https.context())
    try:
        conn.request(method, path, payload, headers)
        response = conn.getresponse()
        raw = response.read(_MAX_RESPONSE + 1)
        if response.status in (401, 403):
            raise BillingError("Payments are not set up correctly (Razorpay rejected the keys).", 503)
        if response.status != 200 or len(raw) > _MAX_RESPONSE:
            raise BillingError("Razorpay could not create the order. Please try again.", 502)
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("unexpected payload")
        return data
    except BillingError:
        raise
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        raise BillingError("Could not reach Razorpay. Check your connection and try again.", 502) from exc
    finally:
        conn.close()


def create_order(user, plan_code: str) -> dict:
    if not configured():
        raise BillingError("Paid plans are not available yet.", 503)
    plan = PLANS.get(plan_code)
    if plan is None:
        raise BillingError("Unknown plan.")
    receipt = f"pt-{user.pk}-{int(timezone.now().timestamp())}"
    order = _request("POST", "/v1/orders", {
        "amount": plan["amount"],
        "currency": CURRENCY,
        "receipt": receipt[:40],
        "notes": {"user": str(user.pk), "plan": plan_code},
    })
    order_id = order.get("id")
    if not (isinstance(order_id, str) and _ID.fullmatch(order_id)) or order.get("amount") != plan["amount"] \
            or order.get("currency") != CURRENCY:
        raise BillingError("Razorpay returned an unexpected order. Please try again.", 502)
    Payment.objects.create(user=user, plan_code=plan_code, amount=plan["amount"], currency=CURRENCY, order_id=order_id)
    return {
        "key_id": settings.RAZORPAY_KEY_ID,
        "order_id": order_id,
        "amount": plan["amount"],
        "currency": CURRENCY,
        "name": "PrepTrack",
        "description": f"PrepTrack Pro · {plan['label']} ({plan['price']}/{plan['period']}) · non-refundable",
        "prefill": {"email": user.email or ""},
    }


def _activate(payment_pk: int, payment_id: str) -> Subscription:
    """Extend access once per paid order; repeated calls are harmless."""
    with transaction.atomic():
        payment = Payment.objects.select_for_update().get(pk=payment_pk)
        sub, _ = Subscription.objects.select_for_update().get_or_create(user_id=payment.user_id)
        if payment.status == Payment.Status.PAID:
            return sub
        now = timezone.now()
        start = max(now, sub.current_period_end or now)
        end = start + timedelta(days=PLANS[payment.plan_code]["days"])
        sub.plan_code = payment.plan_code
        sub.current_period_end = end
        sub.save(update_fields=["plan_code", "current_period_end", "updated_at"])
        payment.status = Payment.Status.PAID
        payment.payment_id = payment_id
        payment.paid_at = now
        payment.period_end = end
        payment.save(update_fields=["status", "payment_id", "paid_at", "period_end"])
        return sub


def verify(user, order_id: str, payment_id: str, signature: str) -> dict:
    """Checkout's success callback: Razorpay signs ``order_id|payment_id`` with the key secret."""
    if not configured():
        raise BillingError("Paid plans are not available yet.", 503)
    if not (_ID.fullmatch(order_id or "") and _ID.fullmatch(payment_id or "") and _SIGNATURE.fullmatch(signature or "")):
        raise BillingError("Invalid payment details.")
    payment = Payment.objects.filter(order_id=order_id, user=user).first()
    if payment is None:
        raise BillingError("Unknown order.", 404)
    expected = hmac.new(settings.RAZORPAY_KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise BillingError("Payment verification failed. If money was deducted, Pro is activated automatically once Razorpay confirms the payment.")
    _activate(payment.pk, payment_id)
    return _subscription_dict(user)


def handle_webhook(body: bytes, signature: str) -> bool:
    """Razorpay signs the raw request body with the webhook secret. Returns True if it activated."""
    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not secret:
        raise BillingError("Webhook is not configured.", 503)
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, (signature or "").strip()):
        raise BillingError("Invalid signature.", 400)
    try:
        event = json.loads(body)
        if event.get("event") not in ("order.paid", "payment.captured"):
            return False
        entity = event["payload"]["payment"]["entity"]
        order_id, payment_id = entity["order_id"], entity["id"]
        amount, currency, state = entity["amount"], entity["currency"], entity.get("status")
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        raise BillingError("Unexpected event payload.", 400) from exc
    if state != "captured" or not (isinstance(order_id, str) and isinstance(payment_id, str) and _ID.fullmatch(payment_id)):
        return False
    payment = Payment.objects.filter(order_id=order_id).first()
    # Only the exact price of the plan that was ordered activates access.
    if payment is None or amount != payment.amount or currency != payment.currency:
        return False
    _activate(payment.pk, payment_id)
    return True
