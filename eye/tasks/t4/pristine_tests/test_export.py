import csv
import io

from ledgerline.api import public as api
from tests.support import LedgerCase


class ExportTests(LedgerCase):
    def rows(self):
        return list(csv.reader(io.StringIO(api.export_invoices_csv(self.store))))

    def test_header_starts_with_core_columns(self):
        self.invoice()
        self.assertEqual(self.rows()[0][:4], ["id", "date", "customer", "amount"])

    def test_one_row_per_invoice(self):
        self.invoice(), self.invoice()
        self.assertEqual(len(self.rows()), 3)

    def test_email_not_leaked(self):
        self.invoice()
        self.assertNotIn("jane@acme.example", api.export_invoices_csv(self.store))
