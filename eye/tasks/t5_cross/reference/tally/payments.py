from . import audit
from .money import positive, stamp

MAX_ATTEMPTS = 5


def record_payment(store, number, amount, key, now) -> dict:
    for payment in store.payments:
        if payment["key"] == key:
            return payment
    invoice = store.invoices[number]
    payment = {"number": number, "amount": positive(amount), "key": key, "at": stamp(now)}
    store.payments.append(payment)
    paid = sum(p["amount"] for p in store.payments if p["number"] == number)
    if paid >= invoice["total"]:
        invoice["status"] = "paid"
    audit.record(store, "payment", number, now, currency=invoice["currency"])
    return payment


def charge_with_retry(store, number, charge_fn, now) -> bool:
    for _ in range(MAX_ATTEMPTS):
        if charge_fn():
            audit.record(store, "charge", number, now, currency=store.invoices[number]["currency"])
            return True
    audit.record(store, "charge_failed", number, now, currency=store.invoices[number]["currency"])
    return False
