"""Per-request owner of the data being read or written.

Every plan-owned query goes through a scoped manager that filters by the active plan,
so a missing scope fails closed (``NoPlan``) instead of reading other learners' rows.
The request middleware sets the scope; ``build_plan`` sets it for scripts and tests.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar

_user: ContextVar[int | None] = ContextVar("preptrack_user", default=None)
_plan: ContextVar[int | None] = ContextVar("preptrack_plan", default=None)
_zone: ContextVar[str | None] = ContextVar("preptrack_zone", default=None)


class NoPlan(RuntimeError):
    """A plan-owned query ran without an active plan (a bug, never a data leak)."""


def user_id() -> int | None:
    return _user.get()


def plan_id() -> int:
    value = _plan.get()
    if value is None:
        raise NoPlan("No study plan is active for this request.")
    return value


def has_plan() -> bool:
    return _plan.get() is not None


def zone() -> str | None:
    return _zone.get()


def use(*, user: int | None, plan=None) -> list:
    """Set the scope without automatic reset; returns tokens for ``restore``."""
    return [_user.set(user), _plan.set(plan.id if plan else None), _zone.set(plan.timezone if plan else None)]


def use_plan(plan) -> None:
    _user.set(plan.user_id)
    _plan.set(plan.id)
    _zone.set(plan.timezone)


def restore(tokens: list) -> None:
    for var, token in zip((_user, _plan, _zone), tokens):
        var.reset(token)


@contextmanager
def activate(plan=None, *, user: int | None = None):
    tokens = use(user=plan.user_id if plan else user, plan=plan)
    try:
        yield plan
    finally:
        restore(tokens)
