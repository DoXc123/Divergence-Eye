import unittest
from datetime import datetime, timezone
from decimal import Decimal

from tally import invoices, money
from tally.store import Store

NOW = datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc)


class Smoke(unittest.TestCase):
    def test_round_amount_is_decimal(self):
        self.assertEqual(money.round_amount("2.345"), Decimal("2.34"))

    def test_create_and_issue(self):
        store = Store()
        inv = invoices.create_invoice(store, "jo@example.com", [(2, "10.00")], "EUR", NOW)
        invoices.issue(store, inv["number"], NOW)
        self.assertEqual(store.invoices[inv["number"]]["status"], "issued")
        self.assertEqual(inv["total"], Decimal("20.00"))
