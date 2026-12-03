"""PrepTrack Pro: a 7-day free trial, then paid features need a plan.

Everything hangs off one manual switch, ``settings.PREPTRACK_PAYMENTS`` (see settings.py).
Off: every learner gets everything free and nothing about trials, plans or payments exists in
the API or the UI. On (set to the launch date): the trial, the plans in Settings and Razorpay
checkout come back. The lock itself only applies once checkout works (Razorpay keys set) and
never in local single-learner mode. Dashboard, roadmap, settings, plans and sign-in always stay
open so a learner can see their plan and pay.
"""
from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.permissions import BasePermission

from .services import billing

TRIAL_DAYS = 7
# Paid features (API path prefixes): daily planner and tasks, schedule, progress,
# weekly assessments, the interview question bank and PrepTrack AI answers.
PAID_PREFIXES = (
    "/api/day/", "/api/tasks/", "/api/today/", "/api/schedule/", "/api/progress/",
    "/api/assessments/", "/api/attempts/", "/api/practice/",
    "/api/tutor/ask/", "/api/tutor/test/", "/api/tutor/models/", "/api/tutor/links/",
)
_FREE = {"trial_days": TRIAL_DAYS, "trial_ends_at": None, "days_left": None, "enforced": False, "locked": False}


class PaymentRequired(APIException):
    status_code = 402
    default_code = "payment_required"
    default_detail = "Your 7-day free trial has ended. Choose a PrepTrack Pro plan in Settings to keep using this feature."


def payments_enabled() -> bool:
    """The PrepTrack Pro switch in settings.py is on."""
    return bool(settings.PREPTRACK_PAYMENTS)


def launch() -> datetime:
    """Start of the launch day written into the switch, in the project's time zone."""
    return timezone.make_aware(datetime.combine(date.fromisoformat(settings.PREPTRACK_PAYMENTS), time.min))


def enforced() -> bool:
    """Paid endpoints answer 402 after the trial: switch on, hosted mode and checkout works."""
    return payments_enabled() and settings.PREPTRACK_AUTH == "supabase" and billing.configured()


def status(user) -> dict:
    if not payments_enabled():
        return {"status": "free", **_FREE}
    if settings.PREPTRACK_AUTH != "supabase":
        return {"status": "local", **_FREE}
    ends = max(user.date_joined, launch()) + timedelta(days=TRIAL_DAYS)
    left = (ends - timezone.now()).total_seconds() / 86400
    if billing.is_pro(user):
        state = "pro"
    else:
        state = "trial" if left > 0 else "expired"
    on = enforced()
    return {"status": state, "trial_days": TRIAL_DAYS, "trial_ends_at": ends,
            "days_left": max(0, math.ceil(left)) if state != "pro" else None,
            "enforced": on, "locked": on and state == "expired"}


class PaidFeature(BasePermission):
    """Default permission: paid endpoints answer 402 once the trial is over (when enforced)."""

    def has_permission(self, request, view):
        if not request.path.startswith(PAID_PREFIXES) or not enforced():
            return True
        user = request.user
        if user is None or not getattr(user, "pk", None):
            return True  # IsAuthenticated already refuses anonymous callers
        if status(user)["locked"]:
            raise PaymentRequired()
        return True
