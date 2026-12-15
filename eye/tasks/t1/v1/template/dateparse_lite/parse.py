"""Parsing: text -> datetime.date. Owned by the parsing worker."""
from __future__ import annotations

import re
from datetime import date

from .errors import ParseError
from .locales import get_locale, month_lookup

# Two-digit years: 00..PIVOT-1 are 20xx, PIVOT..99 are 19xx.
PIVOT = 70
# `auto` order when both numeric parts are 12 or less.
AMBIGUOUS_DEFAULT = "mdy"

_ISO = re.compile(r"^(\d{4})([-/.])(\d{1,2})\2(\d{1,2})$")
_NUMERIC = re.compile(r"^(\d{1,2})([-/.])(\d{1,2})\2(\d{4}|\d{2})$")
_DAY_FIRST = re.compile(r"^(\d{1,2})\.?\s+([^\W\d_]+)\.?,?\s+(\d{4}|\d{2})$")
_MONTH_FIRST = re.compile(r"^([^\W\d_]+)\.?\s+(\d{1,2}),?\s+(\d{4}|\d{2})$")


def expand_year(text: str) -> int:
    """'2021' -> 2021; '05' -> 2005 and '85' -> 1985 (see PIVOT)."""
    yy = int(text)
    if len(text) == 4:
        return yy
    return 2000 + yy if yy <= PIVOT else 1900 + yy


def _make(year: int, month: int, day: int, text: str) -> date:
    try:
        return date(year, month, day)
    except ValueError as exc:
        raise ParseError(f"{text!r}: {exc}") from None


def _resolve_order(locale: str, a: int, b: int, text: str) -> str:
    if locale != "auto":
        return get_locale(locale).order
    if a > 12 and b > 12:
        raise ParseError(f"{text!r}: neither part can be a month")
    if a > 12:
        return "dmy"
    if b > 12:
        return "mdy"
    return AMBIGUOUS_DEFAULT


def _parse_iso(s: str, locale: str) -> date | None:
    m = _ISO.match(s)
    if not m:
        return None
    return _make(int(m.group(1)), int(m.group(3)), int(m.group(4)), s)


def _parse_numeric(s: str, locale: str) -> date | None:
    m = _NUMERIC.match(s)
    if not m:
        return None
    a, b, year = int(m.group(1)), int(m.group(3)), expand_year(m.group(4))
    order = _resolve_order(locale, a, b, s)
    day, month = (a, b) if order == "dmy" else (b, a)
    return _make(year, month, day, s)


def _parse_named(s: str, locale: str) -> date | None:
    months = month_lookup(locale)
    m = _DAY_FIRST.match(s)
    if m:
        day, name, year = int(m.group(1)), m.group(2), m.group(3)
    else:
        m = _MONTH_FIRST.match(s)
        if not m:
            return None
        name, day, year = m.group(1), int(m.group(2)), m.group(3)
    month = months.get(name.casefold())
    if month is None:
        raise ParseError(f"{s!r}: unknown month name {name!r}")
    return _make(expand_year(year), month, day, s)


def parse_date(text: str, locale: str = "en_US") -> date:
    """Parse `text` as a calendar date. `locale` is a key of LOCALES or 'auto'."""
    if locale != "auto":
        get_locale(locale)
    if not isinstance(text, str):
        raise ParseError(f"expected str, got {type(text).__name__}")
    s = " ".join(text.split())
    if not s:
        raise ParseError("empty input")
    for attempt in (_parse_iso, _parse_numeric, _parse_named):
        result = attempt(s, locale)
        if result is not None:
            return result
    raise ParseError(f"{text!r}: unrecognised date format")
