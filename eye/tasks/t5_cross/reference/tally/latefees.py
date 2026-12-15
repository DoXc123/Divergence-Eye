from decimal import Decimal

from . import audit
from .money import round_amount, stamp

RATE = Decimal("0.015")


def apply_late_fee(store, number, now) -> Decimal:
    invoice = store.invoices[number]
    if (invoice["status"] != "issued" or stamp(now) <= invoice["due"]
            or any(r["number"] == number for r in store.refunds)
            or any(f["number"] == number for f in store.fees)):
        return Decimal("0.00")
    fee = round_amount(invoice["total"] * RATE)
    store.fees.append({"number": number, "amount": fee, "at": stamp(now)})
    audit.record(store, "late_fee", number, now, currency=invoice["currency"])
    return fee
