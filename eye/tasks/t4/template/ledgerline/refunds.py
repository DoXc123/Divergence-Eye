"""Refunds. A refund is the only place a negative amount is written."""
from __future__ import annotations

import copy
from decimal import Decimal

from . import audit, ids, timeutil
from .checks import check_amount
from .models import ApprovalRequired, require_status
from .money import fmt, quantize, to_decimal
from .payments import paid_total


def refund_share(line_amount, returned_qty, qty) -> Decimal:
    """The part of a line amount that goes back when returned_qty of qty units are returned."""
    return quantize(to_decimal(line_amount) * to_decimal(returned_qty) / to_decimal(qty))


def refunded_total(store, invoice_id: str) -> Decimal:
    return -sum((Decimal(r["amount"]) for r in store.data["refunds"] if r["invoice_id"] == invoice_id),
                Decimal("0.00"))


def create_refund(store, invoice_id, amount, manager_approved=False):
    inv = store.invoice(invoice_id)
    require_status(inv, "issued", "paid")
    value = check_amount(amount, "refund")
    if not manager_approved:
        raise ApprovalRequired("refunds need the manager-approval flag")
    refund = {"id": ids.next_refund_id(store), "invoice_id": invoice_id, "amount": fmt(-value),
              "currency": inv["currency"], "ts": timeutil.now_iso()}
    store.data["refunds"].append(refund)
    audit.record(store, "refund.created", refund["id"], {"invoice": invoice_id, "amount": refund["amount"]})
    store.save()
    return copy.deepcopy(refund)
