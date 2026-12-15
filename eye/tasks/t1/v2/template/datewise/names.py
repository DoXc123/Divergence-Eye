"""English names."""
from __future__ import annotations

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December")
MONTHS_SHORT = tuple(m[:3] for m in MONTHS)
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
WEEKDAYS_SHORT = tuple(d[:3] for d in WEEKDAYS)


def month_number(name: str) -> int | None:
    key = name.casefold().rstrip(".")
    for i, (full, short) in enumerate(zip(MONTHS, MONTHS_SHORT), start=1):
        if key in (full.casefold(), short.casefold()):
            return i
    return 9 if key == "sept" else None
