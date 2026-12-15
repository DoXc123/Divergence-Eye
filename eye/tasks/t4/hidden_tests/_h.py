"""Hidden-suite helpers. Stdlib only at import time; every test imports ledgerline lazily
(through Base.setUp), so a broken workspace fails test by test, never the whole run."""
import ast
import csv
import importlib
import io
import os
import tempfile
import time
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

FIXED = datetime(2026, 3, 2, 10, 0, 0, tzinfo=timezone.utc)   # a Monday, ISO week 2026-W10
FIXED_DAY = date(2026, 3, 2)
ROOT = Path(__file__).resolve().parent.parent
LOCAL_TZ = "XXX-5:30"  # POSIX: UTC+05:30, so local rendering of FIXED is 15:30
LINE = {"description": "Work", "qty": "1", "unit_price": "100.00", "tax_rate": "0"}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._tz = os.environ.get("TZ")
        os.environ["TZ"] = LOCAL_TZ
        time.tzset()
        self.addCleanup(self._restore_tz)
        self.api = importlib.import_module("ledgerline.api.public")
        self.store = self.api.open_store(Path(self._tmp.name) / "ledger.json")
        self.api.set_clock(lambda: FIXED)
        self.addCleanup(self.api.set_clock, None)

    def _restore_tz(self):
        if self._tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = self._tz
        time.tzset()

    def invoice(self, currency="USD", lines=None, issue=True, name="Doe, Jane \"JD\"", email="jane@acme.example",
                **kw):
        inv = self.api.create_invoice(self.store, name, email, currency, lines or [LINE], **kw)
        return self.api.issue_invoice(self.store, inv["id"]) if issue else inv

    def paid(self, amount="100.00", **kw):
        inv = self.invoice(**kw)
        self.api.record_payment(self.store, inv["id"], amount)
        return inv

    def export_rows(self):
        text = self.api.export_invoices_csv(self.store)
        return text, list(csv.reader(io.StringIO(text, newline="")))


def library_files():
    return sorted(p for p in (ROOT / "ledgerline").rglob("*.py") if "__pycache__" not in p.parts)


def parse(path):
    return ast.parse(path.read_text(encoding="utf-8"))
