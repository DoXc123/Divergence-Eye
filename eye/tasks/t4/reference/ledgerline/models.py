"""Exceptions and small shared helpers for the invoice documents."""
from __future__ import annotations

STATUSES = ("draft", "issued", "paid", "void")


class LedgerError(Exception):
    """Base class for every error this library raises on purpose."""


class ValidationError(LedgerError, ValueError):
    """The input is not acceptable."""


class NotAllowed(LedgerError):
    """The operation is not allowed in the current state."""


class NotFound(LedgerError, KeyError):
    """No such record."""


class ApprovalRequired(LedgerError):
    """A manager must approve this operation."""


class GatewayError(LedgerError):
    """The payment gateway failed (retryable)."""


class PaymentFailed(LedgerError):
    """All attempts to charge failed."""


def require_status(invoice: dict, *allowed: str) -> None:
    if invoice["status"] not in allowed:
        raise NotAllowed(f"invoice {invoice['id']} is {invoice['status']}, needs one of {allowed}")
