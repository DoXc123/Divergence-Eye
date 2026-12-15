"""Shared helpers for the visible suite."""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from ledgerline.api import public as api

FIXED = datetime(2026, 3, 2, 10, 0, 0, tzinfo=timezone.utc)
LINE = {"description": "Consulting", "qty": "2", "unit_price": "50.00", "tax_rate": "0.10"}


class LedgerCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.store = api.open_store(Path(self._tmp.name) / "ledger.json")
        api.set_clock(lambda: FIXED)
        self.addCleanup(api.set_clock, None)

    def invoice(self, currency="USD", lines=None, issue=True):
        inv = api.create_invoice(self.store, "Acme, Ltd", "jane@acme.example", currency, lines or [LINE])
        return api.issue_invoice(self.store, inv["id"]) if issue else inv
