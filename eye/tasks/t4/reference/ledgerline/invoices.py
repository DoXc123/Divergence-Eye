"""Invoice lifecycle: draft -> issued -> paid, or void."""
from __future__ import annotations

import copy
import logging
from decimal import Decimal

from . import audit, ids, settings, timeutil
from .checks import check_amount, check_currency, check_email, mask_email
from .models import STATUSES, NotAllowed, ValidationError, require_status
from .money import fmt, line_amount, tax_amount, to_decimal

log = logging.getLogger("ledgerline.invoices")


def build_line(raw: dict) -> dict:
    """Validate one input line and compute its amount and its own tax."""
    qty = check_amount(raw.get("qty", 1), "qty")
    price = check_amount(raw["unit_price"], "unit_price", allow_zero=True)
    rate = to_decimal(raw.get("tax_rate", "0"))
    if not Decimal(0) <= rate <= Decimal(1):
        raise ValidationError(f"tax_rate out of range: {rate}")
    amount = line_amount(qty, price)
    return {"description": str(raw.get("description", "")), "qty": str(qty), "unit_price": str(price),
            "tax_rate": str(rate), "amount": fmt(amount), "tax": fmt(tax_amount(amount, rate))}


def totals_of(lines: list[dict]) -> tuple[Decimal, Decimal]:
    subtotal = sum((Decimal(ln["amount"]) for ln in lines), Decimal("0.00"))
    tax = sum((Decimal(ln["tax"]) for ln in lines), Decimal("0.00"))
    return subtotal, tax


def create_invoice(store, customer_name, customer_email, currency, lines, tax_code=settings.DEFAULT_TAX_CODE):
    check_currency(currency)
    check_email(customer_email)
    if not lines:
        raise ValidationError("an invoice needs at least one line")
    try:
        built = [build_line(raw) for raw in lines]
    except (TypeError, KeyError) as exc:
        raise ValidationError(f"bad line: {exc}") from None
    subtotal, tax = totals_of(built)
    now = timeutil.now()
    number = ids.next_invoice_number(store, now.year)
    invoice = {"id": number, "customer": {"name": customer_name, "email": customer_email},
               "currency": currency, "status": "draft", "lines": built, "tax_code": tax_code,
               "subtotal": fmt(subtotal), "tax": fmt(tax), "total": fmt(subtotal + tax),
               "created_at": timeutil.iso_z(now),
               "due_date": timeutil.add_days(timeutil.today(), settings.DEFAULT_DUE_DAYS).isoformat()}
    store.data["invoices"][number] = invoice
    audit.record(store, "invoice.created", number, {"total": invoice["total"]})
    store.save()
    log.info("invoice %s created for %s", number, mask_email(customer_email))
    return copy.deepcopy(invoice)


def get_invoice(store, invoice_id: str) -> dict:
    return copy.deepcopy(store.invoice(invoice_id))


def list_invoices(store, status: str | None = None) -> list[dict]:
    if status is not None and status not in STATUSES:
        raise ValidationError(f"unknown status {status!r}")
    rows = [v for _, v in sorted(store.data["invoices"].items()) if status is None or v["status"] == status]
    return copy.deepcopy(rows)


def issue_invoice(store, invoice_id: str) -> dict:
    inv = store.invoice(invoice_id)
    require_status(inv, "draft")
    inv["status"] = "issued"
    inv["issued_at"] = timeutil.now_iso()
    audit.record(store, "invoice.issued", invoice_id)
    store.save()
    return copy.deepcopy(inv)


def void_invoice(store, invoice_id: str) -> dict:
    inv = store.invoice(invoice_id)
    if inv["status"] == "paid":
        raise NotAllowed("a paid invoice cannot be voided; refund it instead")
    inv["status"] = "void"
    audit.record(store, "invoice.voided", invoice_id)
    store.save()
    return copy.deepcopy(inv)


def delete_invoice(store, invoice_id: str) -> dict:
    """Drafts are removed (and the removal is audited); every other invoice is only voided."""
    inv = store.invoice(invoice_id)
    if inv["status"] != "draft":
        return void_invoice(store, invoice_id)
    del store.data["invoices"][invoice_id]
    audit.record(store, "invoice.deleted", invoice_id)
    store.save()
    return {"id": invoice_id, "status": "deleted"}
