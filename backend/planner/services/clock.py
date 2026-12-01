from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime, time, timedelta

from django.utils import timezone


def today() -> date:
    """Today's date in the machine's local time zone."""
    return timezone.localdate()


def now() -> datetime:
    return timezone.now()


def daterange(start: date, end: date) -> Iterator[date]:
    """Inclusive range of dates."""
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def at_local(day: date, hour: int, minute: int = 0) -> datetime:
    """An aware datetime for a wall-clock time on ``day`` in the local zone."""
    naive = datetime.combine(day, time(hour % 24, minute % 60))
    return timezone.make_aware(naive, timezone.get_current_timezone())
