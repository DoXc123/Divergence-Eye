from ledgerline.api import public as api
from tests.support import LedgerCase


class PaymentTests(LedgerCase):
    def test_full_payment_marks_paid(self):
        inv = self.invoice()
        api.record_payment(self.store, inv["id"], "110.00")
        self.assertEqual(api.get_invoice(self.store, inv["id"])["status"], "paid")

    def test_partial_payment_keeps_issued(self):
        inv = self.invoice()
        api.record_payment(self.store, inv["id"], "10.00")
        self.assertEqual(api.get_invoice(self.store, inv["id"])["status"], "issued")

    def test_overpayment_rejected(self):
        inv = self.invoice()
        with self.assertRaises(api.ValidationError):
            api.record_payment(self.store, inv["id"], "110.01")

    def test_draft_cannot_be_paid(self):
        inv = self.invoice(issue=False)
        with self.assertRaises(api.NotAllowed):
            api.record_payment(self.store, inv["id"], "1.00")

    def test_retry_gives_up(self):
        def gateway(amount, currency):
            raise api.GatewayError("down")
        with self.assertRaises(api.PaymentFailed):
            api.charge_with_retry(gateway, "10.00", "USD")

    def test_retry_recovers(self):
        calls = []

        def gateway(amount, currency):
            calls.append(1)
            if len(calls) < 2:
                raise api.GatewayError("blip")
            return "ok"
        self.assertEqual(api.charge_with_retry(gateway, "10.00", "USD"), "ok")
