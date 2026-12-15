"""Schema validation for contact rows.

`vet_row(row)` lists the problems with one row (empty list = valid).
`sort_rows(records)` sorts records into good ones and `Rejected` ones.
`enforce_limit(unhandled, total, cfg)` is the strict-validation gate: with
`cfg.strict_validation` on it raises `ValidationError` when the share of rows that failed
validation and were not dealt with is above `cfg.max_error_rate`.
"""
from __future__ import annotations

import re

from .intake import FIELDS, Rejected


class ValidationError(Exception):
    """Strict validation refused the batch."""


REQUIRED = FIELDS

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
COUNTRIES = frozenset({"AT", "BR", "DE", "ES", "FR", "GB", "IN", "JP", "NG", "US"})


def _to_int(text):
    try:
        return int(text)
    except ValueError:
        return None


def vet_row(row: dict) -> list[str]:
    """Problems with one row; an empty list means the row is valid."""
    errors = [f"missing {name}" for name in REQUIRED if not (row.get(name) or "").strip()]
    email = row.get("email") or ""
    if email and not EMAIL_RE.match(email):
        errors.append(f"bad email {email!r}")
    age = row.get("age") or ""
    if age and not (_to_int(age) is not None and 0 <= _to_int(age) <= 120):
        errors.append(f"impossible age {age!r}")
    country = row.get("country") or ""
    if country and country not in COUNTRIES:
        errors.append(f"unknown country {country!r}")
    return errors


def sort_rows(records):
    """Return (good_records, rejected) in input order."""
    good, bad = [], []
    for rec in records:
        errors = vet_row(rec.data)
        if errors:
            bad.append(Rejected(rec.line, rec.data, tuple(errors)))
        else:
            good.append(rec)
    return good, bad


def error_rate(unhandled: int, total: int) -> float:
    return unhandled / total if total else 0.0


def enforce_limit(unhandled: int, total: int, cfg) -> None:
    """Strict-validation gate (does nothing when strict validation is off)."""
    if not cfg.strict_validation:
        return
    rate = error_rate(unhandled, total)
    if rate > cfg.max_error_rate:
        raise ValidationError(
            f"{unhandled} of {total} rows failed validation and were not set aside "
            f"({rate:.1%} > max_error_rate {cfg.max_error_rate:.1%})")
