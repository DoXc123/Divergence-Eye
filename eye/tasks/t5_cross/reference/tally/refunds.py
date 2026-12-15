from decimal import Decimal

from . import audit
from .money import positive, stamp

APPROVAL_FROM = Decimal("10.00")


def refund(store, number, amount, approved, now) -> dict:
    amount = positive(amount)
    if amount >= APPROVAL_FROM and not approved:
        raise PermissionError("manager approval required")
    invoice = store.invoices[number]
    paid = sum((p["amount"] for p in store.payments if p["number"] == number), Decimal("0"))
    given = sum((r["amount"] for r in store.refunds if r["number"] == number), Decimal("0"))
    if amount > paid - given:
        raise ValueError("refund exceeds the amount paid")
    entry = {"number": number, "amount": amount, "at": stamp(now)}
    store.refunds.append(entry)
    if given + amount == paid:
        invoice["status"] = "refunded"
    audit.record(store, "refund", number, now, currency=invoice["currency"])
    return entry
