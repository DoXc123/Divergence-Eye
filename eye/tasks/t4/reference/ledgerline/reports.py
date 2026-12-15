"""Period reports over created invoices."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from . import timeutil


def period_label(d: date) -> str:
    year, week, _ = d.isocalendar()
    return f"{year:04d}-W{week:02d}"


def period_bounds(d: date) -> tuple[date, date]:
    monday = d - timedelta(days=d.weekday())
    return monday, monday + timedelta(days=6)


def period_report(store, on_date: date) -> dict:
    first, last = period_bounds(on_date)
    rows = [inv for inv in store.data["invoices"].values()
            if inv["status"] != "void" and first <= date.fromisoformat(inv["created_at"][:10]) <= last]
    totals: dict[str, Decimal] = {}
    for inv in rows:
        totals[inv["currency"]] = totals.get(inv["currency"], Decimal("0.00")) + Decimal(inv["total"])
    return {"period": period_label(on_date), "generated_at": timeutil.now_iso(), "count": len(rows),
            "totals": {cur: format(totals[cur], "f") for cur in sorted(totals)}}
