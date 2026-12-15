"""Clock and timestamp helpers. Stored timestamps are UTC; the clock can be injected for tests."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

_CLOCK = None


def set_clock(fn) -> None:
    """Install a callable returning an aware datetime (None restores the system clock)."""
    global _CLOCK
    _CLOCK = fn


def now() -> datetime:
    if _CLOCK is not None:
        return _CLOCK()
    return datetime.now(timezone.utc)


def iso_z(dt: datetime) -> str:
    """Format an aware datetime as UTC ISO-8601."""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now_iso() -> str:
    return iso_z(now())


def today() -> date:
    return now().astimezone(timezone.utc).date()


def add_days(d: date, days: int) -> date:
    return d + timedelta(days=days)
