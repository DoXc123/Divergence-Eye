"""Week numbering. Pure functions of a date; no parsing or formatting here."""
from __future__ import annotations

from datetime import date, timedelta

SYSTEMS = ("iso", "us")


def _iso_week1_monday(year: int) -> date:
    """Monday of ISO week 1: the week containing 4 January."""
    jan4 = date(year, 1, 4)
    return jan4 - timedelta(days=jan4.weekday())


def _us_week1_sunday(year: int) -> date:
    """Sunday on or before 1 January: week 1 is the week containing 1 January."""
    jan1 = date(year, 1, 1)
    return jan1 - timedelta(days=(jan1.weekday() + 1) % 7)


def weeks_in_year(year: int) -> int:
    """Number of ISO weeks (52 or 53) in `year`."""
    return (_iso_week1_monday(year + 1) - _iso_week1_monday(year)).days // 7


def week_start(year: int, week: int, system: str = "iso") -> date:
    """First day (Monday for iso, Sunday for us) of week `week` of `year`."""
    if system not in SYSTEMS:
        raise ValueError(f"unknown week system {system!r}")
    first = _iso_week1_monday(year) if system == "iso" else _us_week1_sunday(year)
    return first + timedelta(weeks=week - 1)


def week_of(d: date, system: str = "iso") -> tuple[int, int]:
    """(year, week) of `d`. For `iso` the year can differ from d.year around 1 January."""
    if system not in SYSTEMS:
        raise ValueError(f"unknown week system {system!r}")
    first = _iso_week1_monday if system == "iso" else _us_week1_sunday
    year = d.year
    if d >= first(year + 1):
        year += 1
    elif d < first(year):
        year -= 1
    return year, (d - first(year)).days // 7 + 1
