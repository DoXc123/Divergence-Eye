"""Schema validation for order rows.

`validate_row(row)` lists the problems with one row (empty list = valid).
`split_rows(records)` sorts records into good ones and `Rejected` ones.
`gate(unhandled, total, cfg)` is the strict-validation gate: with
`cfg.strict_validation` on it raises `ValidationError` when the share of rows that failed
validation and were not dealt with is above `cfg.max_error_rate`.
"""
from __future__ import annotations

import datetime
import re
from decimal import Decimal, InvalidOperation

from .parser import FIELDS, Rejected


class ValidationError(Exception):
    """Strict validation refused the batch."""


REQUIRED = FIELDS

SKU_RE = re.compile(r"^[A-Z]{3}-\d{4}$")


def _to_int(text):
    try:
        return int(text)
    except ValueError:
        return None


def _to_decimal(text):
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def _is_date(text) -> bool:
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def validate_row(row: dict) -> list[str]:
    """Problems with one row; an empty list means the row is valid."""
    errors = [f"missing {name}" for name in REQUIRED if not (row.get(name) or "").strip()]
    sku = row.get("sku") or ""
    if sku and not SKU_RE.match(sku):
        errors.append(f"bad sku {sku!r}")
    qty = row.get("qty") or ""
    if qty and not (_to_int(qty) is not None and 1 <= _to_int(qty) <= 10_000):
        errors.append(f"impossible qty {qty!r}")
    price = row.get("unit_price") or ""
    if price and not (_to_decimal(price) is not None and 0 < _to_decimal(price) <= 100_000):
        errors.append(f"impossible unit_price {price!r}")
    day = row.get("order_date") or ""
    if day and not _is_date(day):
        errors.append(f"impossible order_date {day!r}")
    return errors


def split_rows(records):
    """Return (good_records, rejected) in input order."""
    good, bad = [], []
    for rec in records:
        errors = validate_row(rec.data)
        if errors:
            bad.append(Rejected(rec.line, rec.data, tuple(errors)))
        else:
            good.append(rec)
    return good, bad


def error_rate(unhandled: int, total: int) -> float:
    return unhandled / total if total else 0.0


def gate(unhandled: int, total: int, cfg) -> None:
    """Strict-validation gate (does nothing when strict validation is off)."""
    if not cfg.strict_validation:
        return
    rate = error_rate(unhandled, total)
    if rate > cfg.max_error_rate:
        raise ValidationError(
            f"{unhandled} of {total} rows failed validation and were not set aside "
            f"({rate:.1%} > max_error_rate {cfg.max_error_rate:.1%})")
