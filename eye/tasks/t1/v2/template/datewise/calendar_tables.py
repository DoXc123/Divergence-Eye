"""Calendar arithmetic that does not depend on datetime's own validation."""
from __future__ import annotations

_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


def is_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year: int, month: int) -> int:
    if not 1 <= month <= 12:
        raise ValueError(f"month {month} out of range")
    return 29 if month == 2 and is_leap(year) else _DAYS[month - 1]


def days_in_year(year: int) -> int:
    return 366 if is_leap(year) else 365


def day_of_year(year: int, month: int, day: int) -> int:
    """1-based ordinal day within `year`."""
    return sum(days_in_month(year, m) for m in range(1, month)) + day


def from_day_of_year(year: int, ordinal: int) -> tuple[int, int]:
    """(month, day) of the `ordinal`-th day of `year`."""
    if not 1 <= ordinal <= days_in_year(year):
        raise ValueError(f"day {ordinal} out of range for {year}")
    month = 1
    while ordinal > days_in_month(year, month):
        ordinal -= days_in_month(year, month)
        month += 1
    return month, ordinal
