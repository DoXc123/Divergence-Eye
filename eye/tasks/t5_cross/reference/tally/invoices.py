from datetime import timedelta
from decimal import Decimal

from . import audit
from .money import round_amount, stamp

DUE_DAYS = 14


def create_invoice(store, customer_email, lines, currency, now) -> dict:
    total = Decimal("0.00")
    for qty, price in lines:
        if qty < 0 or Decimal(price) < 0:
            raise ValueError("negative amounts are rejected")
        total += round_amount(qty * Decimal(price))
    number = store.next_number(now.year)
    invoice = {"number": number, "email": customer_email, "currency": currency, "total": total,
               "status": "draft", "created": stamp(now), "due": stamp(now + timedelta(days=DUE_DAYS))}
    store.invoices[number] = invoice
    audit.record(store, "create", number, now)
    return invoice


def issue(store, number, now) -> None:
    store.invoices[number]["status"] = "issued"
    audit.record(store, "issue", number, now)


def void(store, number, now) -> None:
    store.invoices[number]["status"] = "void"
    audit.record(store, "void", number, now)


def delete(store, number, now) -> None:
    if store.invoices[number]["status"] != "draft":
        raise ValueError("only drafts may be deleted")
    del store.invoices[number]
    audit.record(store, "delete", number, now)
