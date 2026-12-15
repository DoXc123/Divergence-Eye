"""Reading: text -> datetime.date. Owned by the reading worker."""
from __future__ import annotations

import re
from datetime import date

from .calendar_tables import days_in_month, from_day_of_year
from .errors import ReadError
from .names import month_number

# Two-digit years under century="window": WINDOW_PIVOT..99 are read as 19xx and
# 00..WINDOW_PIVOT-1 as 20xx.
WINDOW_PIVOT = 69

ORDERS = ("dmy", "mdy", "ymd")
CENTURIES = ("window", "strict")

_ORDINAL = re.compile(r"^(\d{4})-(\d{3})$")
_NUMERIC = re.compile(r"^(\d{1,4})([./-])(\d{1,2})\2(\d{1,4})$")
_NAMED_DAY_FIRST = re.compile(r"^(\d{1,2})[\s-]+([A-Za-z]+)\.?[\s-]+(\d{4}|\d{2})$")
_NAMED_MONTH_FIRST = re.compile(r"^([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4}|\d{2})$")


def _year(text: str, century: str, original: str) -> int:
    if len(text) == 4:
        return int(text)
    if len(text) != 2:
        raise ReadError(f"{original!r}: year must have 2 or 4 digits")
    if century == "strict":
        raise ReadError(f"{original!r}: two-digit year not allowed with century='strict'")
    yy = int(text)
    return 1900 + yy if yy >= WINDOW_PIVOT else 2000 + yy


def _build(year: int, month: int, day: int, original: str) -> date:
    if not 1 <= month <= 12:
        raise ReadError(f"{original!r}: month {month} out of range")
    if not 1 <= day <= days_in_month(year, month):
        raise ReadError(f"{original!r}: day {day} out of range for {year}-{month:02d}")
    return date(year, month, day)


def _read_numeric(m: re.Match, order: str, century: str, text: str) -> date:
    a, b, c = m.group(1), m.group(3), m.group(4)
    if len(a) == 4:
        year_s, month_s, day_s = a, b, c
    elif order == "dmy":
        day_s, month_s, year_s = a, b, c
    elif order == "mdy":
        month_s, day_s, year_s = a, b, c
    else:
        year_s, month_s, day_s = a, b, c
    return _build(_year(year_s, century, text), int(month_s), int(day_s), text)


def read_date(text: str, order: str = "dmy", century: str = "window") -> date:
    """Read `text` as a calendar date.

    order    layout of all-numeric dates: "dmy", "mdy" or "ymd"
    century  "window" (two-digit years via WINDOW_PIVOT) or "strict" (reject them)
    """
    if order not in ORDERS:
        raise ValueError(f"order must be one of {ORDERS}")
    if century not in CENTURIES:
        raise ValueError(f"century must be one of {CENTURIES}")
    if not isinstance(text, str):
        raise ReadError(f"expected str, got {type(text).__name__}")
    s = " ".join(text.split())
    if not s:
        raise ReadError("empty input")

    m = _ORDINAL.match(s)
    if m:
        year, ordinal = int(m.group(1)), int(m.group(2))
        try:
            month, day = from_day_of_year(year, ordinal)
        except ValueError as exc:
            raise ReadError(f"{text!r}: {exc}") from None
        return date(year, month, day)

    m = _NUMERIC.match(s)
    if m:
        return _read_numeric(m, order, century, text)

    m = _NAMED_DAY_FIRST.match(s)
    if m:
        day_s, name, year_s = m.groups()
    else:
        m = _NAMED_MONTH_FIRST.match(s)
        if not m:
            raise ReadError(f"{text!r}: unrecognised date format")
        name, day_s, year_s = m.groups()
    month = month_number(name)
    if month is None:
        raise ReadError(f"{text!r}: unknown month name {name!r}")
    return _build(_year(year_s, century, text), month, int(day_s), text)
