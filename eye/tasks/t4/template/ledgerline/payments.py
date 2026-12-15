"""Payments against issued invoices, and the retrying gateway call."""
from __future__ import annotations

import copy
from decimal import Decimal

from . import audit, ids, settings, timeutil
from .checks import check_amount
from .models import GatewayError, PaymentFailed, ValidationError, require_status
from .money import fmt


def charge_with_retry(gateway, amount, currency):
    """Call gateway(amount, currency); retry on GatewayError, at most settings.MAX_RETRIES attempts."""
    last = None
    for _ in range(settings.MAX_RETRIES):
        try:
            return gateway(amount, currency)
        except GatewayError as exc:
            last = exc
    raise PaymentFailed(f"gave up after {settings.MAX_RETRIES} attempts: {last}")


def paid_total(store, invoice_id: str) -> Decimal:
    return sum((Decimal(p["amount"]) for p in store.data["payments"] if p["invoice_id"] == invoice_id),
               Decimal("0.00"))


def record_payment(store, invoice_id, amount, method="card"):
    inv = store.invoice(invoice_id)
    require_status(inv, "issued")
    value = check_amount(amount, "payment")
    if paid_total(store, invoice_id) + value > Decimal(inv["total"]):
        raise ValidationError("payment exceeds the open balance")
    payment = {"id": ids.next_payment_id(store), "invoice_id": invoice_id, "amount": fmt(value),
               "currency": inv["currency"], "method": method, "ts": timeutil.now_iso()}
    store.data["payments"].append(payment)
    if paid_total(store, invoice_id) >= Decimal(inv["total"]):
        inv["status"] = "paid"
    audit.record(store, "payment.recorded", payment["id"], {"invoice": invoice_id, "amount": payment["amount"]})
    store.save()
    return copy.deepcopy(payment)
