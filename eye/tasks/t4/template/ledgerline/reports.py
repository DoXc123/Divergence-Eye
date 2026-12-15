"""Period reports over created invoices."""
from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal

from . import timeutil


def period_label(d: date) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def period_bounds(d: date) -> tuple[date, date]:
    return date(d.year, d.month, 1), date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def period_report(store, on_date: date) -> dict:
    first, last = period_bounds(on_date)
    rows = [inv for inv in store.data["invoices"].values()
            if inv["status"] != "void" and first <= date.fromisoformat(inv["created_at"][:10]) <= last]
    total = sum((Decimal(inv["total"]) for inv in rows), Decimal("0.00"))
    return {"period": period_label(on_date), "generated_at": timeutil.now_iso(), "count": len(rows),
            "total": format(total, "f")}
