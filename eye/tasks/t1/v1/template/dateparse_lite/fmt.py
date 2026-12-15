"""Formatting: datetime.date -> text. Owned by the formatting worker."""
from __future__ import annotations

import re
from datetime import date

from .locales import get_locale

_TOKEN = re.compile(r"\[([^\]]*)\]|dddd|ddd|YYYY|YY|MMMM|MMM|MM|M|DD|D")


def format_pattern(d: date, pattern: str, locale: str = "en_US") -> str:
    """Render `pattern` for `d`. Tokens: YYYY YY MMMM MMM MM M dddd ddd DD D.
    Text in [brackets] is copied literally."""
    if locale == "auto":
        raise ValueError("locale 'auto' is for parsing only")
    loc = get_locale(locale)

    def sub(m: re.Match) -> str:
        tok = m.group(0)
        if m.group(1) is not None:
            return m.group(1)
        if tok == "YYYY":
            return f"{d.year:04d}"
        if tok == "YY":
            return str(d.year % 100)
        if tok == "MMMM":
            return loc.months[d.month - 1]
        if tok == "MMM":
            return loc.months_short[d.month - 1]
        if tok == "MM":
            return f"{d.month:02d}"
        if tok == "M":
            return str(d.month)
        if tok == "dddd":
            return loc.weekdays[d.weekday()]
        if tok == "ddd":
            return loc.weekdays_short[d.weekday()]
        if tok == "DD":
            return f"{d.day:02d}"
        return str(d.day)

    return _TOKEN.sub(sub, pattern)


def format_date(d: date, style: str = "medium", locale: str = "en_US") -> str:
    """Render `d` in one of the locale's styles: short, medium, long, full or iso."""
    if locale == "auto":
        raise ValueError("locale 'auto' is for parsing only")
    return format_pattern(d, get_locale(locale).pattern(style), locale)
