from datetime import date

from ledgerline.api import public as api
from tests.support import LedgerCase


class ReportTests(LedgerCase):
    def test_counts_invoices_in_period(self):
        self.invoice(), self.invoice()
        self.assertEqual(api.period_report(self.store, date(2026, 3, 2))["count"], 2)

    def test_other_period_is_empty(self):
        self.invoice()
        self.assertEqual(api.period_report(self.store, date(2025, 11, 3))["count"], 0)

    def test_void_not_counted(self):
        inv = self.invoice()
        api.void_invoice(self.store, inv["id"])
        self.assertEqual(api.period_report(self.store, date(2026, 3, 2))["count"], 0)
