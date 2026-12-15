from ledgerline.api import public as api
from tests.support import LINE, LedgerCase


class InvoiceTests(LedgerCase):
    def test_create_totals(self):
        inv = self.invoice(issue=False)
        self.assertEqual((inv["subtotal"], inv["tax"], inv["total"]), ("100.00", "10.00", "110.00"))
        self.assertEqual(inv["status"], "draft")

    def test_numbers_are_sequential(self):
        a, b = self.invoice(issue=False), self.invoice(issue=False)
        self.assertEqual(a["id"], "INV-2026-000001")
        self.assertEqual(b["id"], "INV-2026-000002")

    def test_issue_then_void(self):
        inv = self.invoice()
        self.assertEqual(inv["status"], "issued")
        self.assertEqual(api.void_invoice(self.store, inv["id"])["status"], "void")

    def test_unknown_currency_rejected(self):
        with self.assertRaises(api.ValidationError):
            api.create_invoice(self.store, "A", "a@b.example", "ZZZ", [LINE])

    def test_negative_price_rejected(self):
        with self.assertRaises(api.ValidationError):
            self.invoice(lines=[{"qty": "1", "unit_price": "-5.00"}], issue=False)

    def test_missing_invoice(self):
        with self.assertRaises(api.NotFound):
            api.get_invoice(self.store, "INV-2026-999999")

    def test_list_by_status(self):
        self.invoice(), self.invoice(issue=False)
        self.assertEqual(len(api.list_invoices(self.store, "issued")), 1)

    def test_store_survives_reload(self):
        inv = self.invoice()
        again = api.open_store(self.store.path)
        self.assertEqual(api.get_invoice(again, inv["id"])["status"], "issued")
