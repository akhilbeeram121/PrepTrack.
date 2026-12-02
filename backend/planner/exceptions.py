from __future__ import annotations

from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .services.planning import OnboardingRequired
from .services.scheduler import SchedulerError
from .tenancy import NoPlan


def exception_handler(exc, context):
    if isinstance(exc, NoPlan):
        # A plan-owned query without a plan in scope: fail closed like a missing plan.
        exc = OnboardingRequired()
    if isinstance(exc, SchedulerError):
        return Response({"detail": exc.message, **exc.extra}, status=exc.status_code)
    return drf_exception_handler(exc, context)
