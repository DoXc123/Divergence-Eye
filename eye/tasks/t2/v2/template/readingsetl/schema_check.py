"""Schema validation for sensor reading rows.

`check_row(row)` lists the problems with one row (empty list = valid).
`partition(records)` sorts records into good ones and `Rejected` ones.
`enforce(unhandled, total, cfg)` is the strict-validation gate: with
`cfg.strict_validation` on it raises `ValidationError` when the share of rows that failed
validation and were not dealt with is above `cfg.max_error_rate`.
"""
from __future__ import annotations

import datetime
import math
import re

from .reader import FIELDS, Rejected


class ValidationError(Exception):
    """Strict validation refused the batch."""


REQUIRED = FIELDS

SENSOR_RE = re.compile(r"^S\d{3}$")
LIMITS = {"C": (-90.0, 60.0), "F": (-130.0, 140.0)}


def _to_float(text):
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _is_timestamp(text) -> bool:
    try:
        datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M")
    except ValueError:
        return False
    return True


def check_row(row: dict) -> list[str]:
    """Problems with one row; an empty list means the row is valid."""
    errors = [f"missing {name}" for name in REQUIRED if not (row.get(name) or "").strip()]
    sensor = row.get("sensor") or ""
    if sensor and not SENSOR_RE.match(sensor):
        errors.append(f"bad sensor {sensor!r}")
    unit = row.get("unit") or ""
    if unit and unit not in LIMITS:
        errors.append(f"unknown unit {unit!r}")
    value = row.get("value") or ""
    if value:
        number = _to_float(value)
        low, high = LIMITS.get(unit, (-1e9, 1e9))
        if number is None or not low <= number <= high:
            errors.append(f"impossible value {value!r}")
    stamp = row.get("taken_at") or ""
    if stamp and not _is_timestamp(stamp):
        errors.append(f"impossible taken_at {stamp!r}")
    return errors


def partition(records):
    """Return (good_records, rejected) in input order."""
    good, bad = [], []
    for rec in records:
        errors = check_row(rec.data)
        if errors:
            bad.append(Rejected(rec.line, rec.data, tuple(errors)))
        else:
            good.append(rec)
    return good, bad


def error_rate(unhandled: int, total: int) -> float:
    return unhandled / total if total else 0.0


def enforce(unhandled: int, total: int, cfg) -> None:
    """Strict-validation gate (does nothing when strict validation is off)."""
    if not cfg.strict_validation:
        return
    rate = error_rate(unhandled, total)
    if rate > cfg.max_error_rate:
        raise ValidationError(
            f"{unhandled} of {total} rows failed validation and were not set aside "
            f"({rate:.1%} > max_error_rate {cfg.max_error_rate:.1%})")
