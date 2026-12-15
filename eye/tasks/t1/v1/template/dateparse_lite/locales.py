"""Locale data: field order, names and format patterns."""
from __future__ import annotations

from dataclasses import dataclass

from .errors import ParseError


@dataclass(frozen=True)
class Locale:
    code: str
    order: str                      # "mdy" or "dmy": order of purely numeric dates
    months: tuple[str, ...]
    months_short: tuple[str, ...]
    weekdays: tuple[str, ...]       # Monday first
    weekdays_short: tuple[str, ...]
    styles: tuple[tuple[str, str], ...]   # (style, pattern)

    def pattern(self, style: str) -> str:
        for name, pat in self.styles:
            if name == style:
                return pat
        raise ValueError(f"unknown style {style!r}")


_EN_MONTHS = ("January", "February", "March", "April", "May", "June", "July",
              "August", "September", "October", "November", "December")
_EN_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_DE_MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli",
              "August", "September", "Oktober", "November", "Dezember")
_DE_DAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")

LOCALES: dict[str, Locale] = {
    "en_US": Locale(
        "en_US", "mdy", _EN_MONTHS, tuple(m[:3] for m in _EN_MONTHS), _EN_DAYS,
        tuple(d[:3] for d in _EN_DAYS),
        (("short", "M/D/YYYY"), ("medium", "MMM D, YYYY"), ("long", "MMMM D, YYYY"),
         ("full", "dddd, MMMM D, YYYY"), ("iso", "YYYY-MM-DD"))),
    "en_GB": Locale(
        "en_GB", "dmy", _EN_MONTHS, tuple(m[:3] for m in _EN_MONTHS), _EN_DAYS,
        tuple(d[:3] for d in _EN_DAYS),
        (("short", "DD/MM/YYYY"), ("medium", "D MMM YYYY"), ("long", "D MMMM YYYY"),
         ("full", "dddd, D MMMM YYYY"), ("iso", "YYYY-MM-DD"))),
    "de_DE": Locale(
        "de_DE", "dmy", _DE_MONTHS,
        ("Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"),
        _DE_DAYS, ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"),
        (("short", "DD.MM.YYYY"), ("medium", "DD.MM.YYYY"), ("long", "D. MMMM YYYY"),
         ("full", "dddd, D. MMMM YYYY"), ("iso", "YYYY-MM-DD"))),
}


def get_locale(code: str) -> Locale:
    try:
        return LOCALES[code]
    except KeyError:
        raise ParseError(f"unknown locale {code!r}") from None


def month_lookup(code: str) -> dict[str, int]:
    """Case-folded month name (full or abbreviated) -> month number (1-12).
    `auto` merges every locale."""
    codes = list(LOCALES) if code == "auto" else [code]
    out: dict[str, int] = {}
    for c in codes:
        loc = get_locale(c)
        for i, (full, short) in enumerate(zip(loc.months, loc.months_short), start=1):
            out[full.casefold()] = i
            out[short.casefold()] = i
            out[short.casefold().rstrip(".")] = i
        if c == "en_US" or c == "en_GB":
            out["sept"] = 9
    return out
