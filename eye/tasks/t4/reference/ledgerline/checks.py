"""Input validation helpers."""
from __future__ import annotations

import re
from decimal import Decimal

from .models import ValidationError
from .money import to_decimal

ISO_4217 = frozenset("""USD EUR GBP CHF JPY CAD AUD NZD SEK NOK DKK PLN CZK HUF CNY INR BRL MXN ZAR SGD HKD""".split())
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def check_currency(code) -> str:
    if not isinstance(code, str) or code not in ISO_4217:
        raise ValidationError(f"unknown currency {code!r}")
    return code


def check_email(email) -> str:
    if not isinstance(email, str) or not _EMAIL.match(email):
        raise ValidationError(f"bad e-mail address {email!r}")
    return email


def mask_email(email: str) -> str:
    """j***@example.com: keep the first letter and the domain."""
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"


def check_amount(value, what: str = "amount", allow_zero: bool = False) -> Decimal:
    try:
        d = to_decimal(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{what}: {exc}") from None
    if d < 0 or (d == 0 and not allow_zero):
        raise ValidationError(f"{what} must be positive, got {d}")
    return d
