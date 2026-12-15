"""Rendering: datetime.date -> text. Owned by the rendering worker."""
from __future__ import annotations

import re
from datetime import date

from .calendar_tables import day_of_year
from .names import MONTHS, MONTHS_SHORT, WEEKDAYS, WEEKDAYS_SHORT

_DIRECTIVE = re.compile(r"%(.)", re.S)


def _directive(d: date, ch: str) -> str:
    if ch == "Y":
        return f"{d.year:04d}"
    if ch == "y":
        return f"{d.year % 100:02d}"
    if ch == "m":
        return f"{d.month:02d}"
    if ch == "d":
        return f"{d.day:02d}"
    if ch == "e":
        return f"{d.day:2d}"
    if ch == "b":
        return MONTHS_SHORT[d.month - 1]
    if ch == "B":
        return MONTHS[d.month - 1]
    if ch == "a":
        return WEEKDAYS_SHORT[d.weekday()]
    if ch == "A":
        return WEEKDAYS[d.weekday()]
    if ch == "j":
        return str(day_of_year(d.year, d.month, d.day))
    if ch == "u":
        return str(d.isoweekday())
    if ch == "%":
        return "%"
    raise ValueError(f"unknown directive %{ch}")


def render(d: date, pattern: str = "%Y-%m-%d") -> str:
    """Format `d` with strftime-style directives:
    %Y %y %m %d %e (space-padded day) %b %B %a %A %j (001-366) %u (1=Monday) %%."""
    return _DIRECTIVE.sub(lambda m: _directive(d, m.group(1)), pattern)
