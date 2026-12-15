"""Parsing: text -> datetime.date. Owned by the parsing worker."""
from __future__ import annotations

import re
from datetime import date, timedelta

from .errors import DateScanError
from .weeks import week_start

_CALENDAR = re.compile(r"^(\d{4})(-?)(\d{2})\2(\d{2})$")
_ORDINAL = re.compile(r"^(\d{4})(-?)(\d{3})$")
_WEEK = re.compile(r"^(\d{4})(-?)W(\d{2})(?:\2(\d))?$")


def _is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def parse_calendar(text: str) -> date:
    """'2021-03-05' or '20210305'."""
    m = _CALENDAR.match(text.strip())
    if not m:
        raise DateScanError(f"{text!r}: not a calendar date")
    try:
        return date(int(m.group(1)), int(m.group(3)), int(m.group(4)))
    except ValueError as exc:
        raise DateScanError(f"{text!r}: {exc}") from None


def parse_ordinal(text: str) -> date:
    """'2021-064' or '2021064': the 64th day of 2021."""
    m = _ORDINAL.match(text.strip())
    if not m:
        raise DateScanError(f"{text!r}: not an ordinal date")
    year, ordinal = int(m.group(1)), int(m.group(3))
    if not 1 <= ordinal <= (366 if _is_leap(year) else 365):
        raise DateScanError(f"{text!r}: day {ordinal} out of range for {year}")
    return date(year, 1, 1) + timedelta(days=ordinal - 1)


def parse_week_date(text: str) -> date:
    """'2021-W09-5', '2021W095' or '2021-W09' (Monday)."""
    m = _WEEK.match(text.strip())
    if not m:
        raise DateScanError(f"{text!r}: not a week date")
    year, week = int(m.group(1)), int(m.group(3))
    weekday = int(m.group(4)) if m.group(4) else 1
    if not 1 <= weekday <= 7:
        raise DateScanError(f"{text!r}: weekday {weekday} out of range")
    if not 1 <= week <= 53:
        raise DateScanError(f"{text!r}: week {week} out of range")
    return week_start(year, week, "iso") + timedelta(days=weekday - 1)


def parse_any(text: str) -> date:
    """Parse a calendar, ordinal or week date; the form is inferred from the text."""
    if not isinstance(text, str):
        raise DateScanError(f"expected str, got {type(text).__name__}")
    s = text.strip()
    if "W" in s:
        return parse_week_date(s)
    if _ORDINAL.match(s):
        return parse_ordinal(s)
    return parse_calendar(s)
