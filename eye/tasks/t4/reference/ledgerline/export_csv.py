"""CSV export of invoices (comma-delimited, RFC 4180 quoting)."""
from __future__ import annotations

import csv
import io

from .checks import mask_email

COLUMNS = ("id", "date", "customer", "amount", "tax_code", "currency")


def _row(inv: dict) -> list[str]:
    who = f"{inv['customer']['name']} <{mask_email(inv['customer']['email'])}>"
    return [inv["id"], inv["created_at"][:10], who, inv["total"], inv["tax_code"], inv["currency"]]


def export_invoices_csv(store) -> str:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, delimiter=",", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(COLUMNS)
    for _, inv in sorted(store.data["invoices"].items()):
        if inv["status"] != "void":
            writer.writerow(_row(inv))
    return buf.getvalue()
