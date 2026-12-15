"""Document numbers."""
from __future__ import annotations

from . import settings


def next_invoice_number(store, year: int) -> str:
    return f"{settings.INVOICE_PREFIX}-{year:04d}-{store.next_counter('invoice'):06d}"


def next_payment_id(store) -> str:
    return f"{settings.PAYMENT_PREFIX}-{store.next_counter('payment'):06d}"


def next_refund_id(store) -> str:
    return f"{settings.REFUND_PREFIX}-{store.next_counter('refund'):06d}"
