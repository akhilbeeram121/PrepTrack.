from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from django.utils import timezone

from .. import tenancy


@lru_cache(maxsize=256)
def _zone_named(name: str):
    try:
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001
        return None


def zone():
    """The active learner's time zone, or the server's when no plan is active."""
    name = tenancy.zone()
    return (_zone_named(name) if name else None) or timezone.get_current_timezone()


def today() -> date:
    """Today's date in the learner's time zone."""
    return timezone.localdate(timezone=zone())


def now() -> datetime:
    return timezone.now()


def daterange(start: date, end: date) -> Iterator[date]:
    """Inclusive range of dates."""
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def at_local(day: date, hour: int, minute: int = 0) -> datetime:
    """An aware datetime for a wall-clock time on ``day`` in the learner's zone."""
    naive = datetime.combine(day, time(hour % 24, minute % 60))
    return timezone.make_aware(naive, zone())
