"""7-day free trial, then paid features need PrepTrack Pro.

The lock only applies once checkout works (Razorpay configured), or when
PREPTRACK_PAYWALL=on. Local single-learner mode is always free. Dashboard, roadmap,
settings, plans and sign-in stay open so a learner can always see their plan and pay.
"""
from __future__ import annotations

import math
from datetime import timedelta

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


class PaymentRequired(APIException):
    status_code = 402
    default_code = "payment_required"
    default_detail = "Your 7-day free trial has ended. Choose a PrepTrack Pro plan in Settings to keep using this feature."


def enforced() -> bool:
    if settings.PREPTRACK_AUTH != "supabase" or settings.PREPTRACK_PAYWALL == "off":
        return False
    return settings.PREPTRACK_PAYWALL == "on" or billing.configured()


def status(user) -> dict:
    if settings.PREPTRACK_AUTH != "supabase":
        return {"status": "local", "trial_days": TRIAL_DAYS, "trial_ends_at": None, "days_left": None,
                "enforced": False, "locked": False}
    ends = user.date_joined + timedelta(days=TRIAL_DAYS)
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
