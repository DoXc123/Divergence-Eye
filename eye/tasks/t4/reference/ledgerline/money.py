"""Decimal money helpers. Floats are refused so that no binary rounding error can enter."""
from __future__ import annotations

from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


def to_decimal(value) -> Decimal:
    """Convert int, str or Decimal to a finite Decimal. Floats and bools raise TypeError."""
    if isinstance(value, (float, bool)) or not isinstance(value, (int, str, Decimal)):
        raise TypeError(f"amounts must be int, str or Decimal, not {type(value).__name__}")
    try:
        d = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"not a number: {value!r}") from None
    if not d.is_finite():
        raise ValueError(f"not a finite number: {value!r}")
    return d


def quantize(value, rounding=ROUND_HALF_EVEN) -> Decimal:
    """Round to cents. The default rounding is half-even."""
    return to_decimal(value).quantize(CENT, rounding=rounding)


def money(value) -> Decimal:
    return quantize(value)


def line_amount(qty, unit_price) -> Decimal:
    return quantize(to_decimal(qty) * to_decimal(unit_price))


def tax_amount(amount, rate) -> Decimal:
    """Tax on one line amount."""
    return quantize(to_decimal(amount) * to_decimal(rate), ROUND_HALF_UP)


def fmt(value: Decimal) -> str:
    return format(value, "f")
