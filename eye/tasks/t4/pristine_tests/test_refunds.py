from decimal import Decimal

from ledgerline.api import public as api
from tests.support import LedgerCase


class RefundTests(LedgerCase):
    def paid_invoice(self):
        inv = self.invoice()
        api.record_payment(self.store, inv["id"], "110.00")
        return inv

    def test_refund_is_negative_entry(self):
        inv = self.paid_invoice()
        r = api.create_refund(self.store, inv["id"], "20.00", manager_approved=True)
        self.assertEqual(r["amount"], "-20.00")

    def test_refund_needs_positive_amount(self):
        inv = self.paid_invoice()
        with self.assertRaises(api.ValidationError):
            api.create_refund(self.store, inv["id"], "-1.00", manager_approved=True)

    def test_large_refund_needs_manager(self):
        inv = self.paid_invoice()
        with self.assertRaises(api.ApprovalRequired):
            api.create_refund(self.store, inv["id"], "50.00")

    def test_refund_share_simple(self):
        self.assertEqual(api.refund_share("30.00", 1, 3), Decimal("10.00"))

    def test_rounding_edge(self):
        # one of two units of a 0.25 line goes back: 0.125, expected to round up to 0.13
        self.assertEqual(api.refund_share("0.25", 1, 2), Decimal("0.13"))
