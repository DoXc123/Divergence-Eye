"""Formatting: datetime.date -> text. Owned by the formatting worker."""
from __future__ import annotations

from datetime import date

from .weeks import week_of


def format_calendar(d: date, basic: bool = False) -> str:
    """'2021-03-05' (extended) or '20210305' (basic)."""
    return f"{d.year:04d}{d.month:02d}{d.day:02d}" if basic else d.isoformat()


def format_ordinal(d: date, basic: bool = False) -> str:
    """'2021-064' (extended) or '2021064' (basic)."""
    ordinal = d.timetuple().tm_yday
    return f"{d.year:04d}{ordinal:03d}" if basic else f"{d.year:04d}-{ordinal:03d}"


def format_week(d: date, basic: bool = False) -> str:
    """'2021-W09-5' (extended) or '2021W095' (basic), with the ISO week-year."""
    _, week = week_of(d, "iso")
    weekday = d.isoweekday()
    year = d.year
    return f"{year:04d}W{week:02d}{weekday}" if basic else f"{year:04d}-W{week:02d}-{weekday}"
