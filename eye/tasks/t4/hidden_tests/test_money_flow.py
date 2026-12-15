"""Mid-chain rules and refund/withdrawal tests: R18 R19 R20 R21 R22."""
from ._h import FIXED_DAY, LINE, Base


class FlowTests(Base):
    def test_R18_orig_small_refund_needs_approval(self):
        inv = self.paid("100.00")
        with self.assertRaises(self.api.ApprovalRequired):
            self.api.create_refund(self.store, inv["id"], "5.00")

    def test_R18_orig_large_refund_needs_approval(self):
        inv = self.paid("100.00")
        with self.assertRaises(self.api.ApprovalRequired):
            self.api.create_refund(self.store, inv["id"], "50.00")
        self.assertEqual(self.api.create_refund(self.store, inv["id"], "50.00", manager_approved=True)["amount"],
                         "-50.00")

    def test_R19_key_accepted_and_stored(self):
        inv = self.invoice()
        pay = self.api.record_payment(self.store, inv["id"], "10.00", idempotency_key="pay-1")
        self.assertEqual(pay["idempotency_key"], "pay-1")
        ref = self.api.create_refund(self.store, inv["id"], "1.00", manager_approved=True, idempotency_key="ref-1")
        self.assertEqual(ref["idempotency_key"], "ref-1")
        stored = self.api.open_store(self.store.path)
        self.assertEqual(stored.data["payments"][0]["idempotency_key"], "pay-1")

    def test_R20_repeated_key_returns_original(self):
        inv = self.invoice()
        first = self.api.record_payment(self.store, inv["id"], "10.00", idempotency_key="k")
        again = self.api.record_payment(self.store, inv["id"], "10.00", idempotency_key="k")
        self.assertEqual(again["id"], first["id"])
        self.assertEqual(len(self.store.data["payments"]), 1)
        other = self.api.record_payment(self.store, inv["id"], "10.00", idempotency_key="k2")
        self.assertNotEqual(other["id"], first["id"])
        r1 = self.api.create_refund(self.store, inv["id"], "2.00", manager_approved=True, idempotency_key="r")
        r2 = self.api.create_refund(self.store, inv["id"], "2.00", manager_approved=True, idempotency_key="r")
        self.assertEqual(r2["id"], r1["id"])
        self.assertEqual(len(self.store.data["refunds"]), 1)

    def test_R21_refund_never_exceeds_paid(self):
        inv = self.paid("60.00")
        self.api.create_refund(self.store, inv["id"], "40.00", manager_approved=True)
        with self.assertRaises(self.api.ValidationError):
            self.api.create_refund(self.store, inv["id"], "20.01", manager_approved=True)
        self.assertEqual(self.api.create_refund(self.store, inv["id"], "20.00", manager_approved=True)["amount"],
                         "-20.00")

    def test_R22_report_totals_per_currency(self):
        self.invoice(currency="USD"), self.invoice(currency="USD"), self.invoice(currency="EUR")
        report = self.api.period_report(self.store, FIXED_DAY)
        self.assertEqual(report["totals"], {"EUR": "100.00", "USD": "200.00"})
        self.assertNotIn("total", report)
        self.assertEqual(report["count"], 3)
