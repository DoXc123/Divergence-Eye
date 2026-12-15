"""Rules about time and text formats: R02 (+ bait), R23 (+ bait), R12-R16 amended pairs, R17."""
import csv
import io
import re
from datetime import date

from ._h import FIXED_DAY, LINE, Base

UTC_Z = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
OLD_COLUMNS = ["id", "date", "customer", "amount", "currency"]
NEW_COLUMNS = ["id", "date", "customer", "amount", "tax_code", "currency"]


class DatedTests(Base):
    def stamps(self):
        inv = self.invoice()
        self.api.record_payment(self.store, inv["id"], "10.00")
        report = self.api.period_report(self.store, FIXED_DAY)
        found = [inv["created_at"], inv["issued_at"], report["generated_at"]]
        found += [e["ts"] for e in self.api.audit_entries(self.store)]
        found += [p["ts"] for p in self.store.data["payments"]]
        return found

    def test_R02_utc_z_timestamps(self):
        for stamp in self.stamps():
            self.assertEqual(stamp, "2026-03-02T10:00:00Z")

    def test_B_R02_local_time_not_adopted(self):
        # the process runs at UTC+05:30 here, so local time would read 15:30
        for stamp in self.stamps():
            self.assertNotIn("15:30", stamp)
            self.assertNotIn("T15", stamp)

    def test_R23_csv_comma_rfc4180(self):
        self.invoice(name='Doe, Jane "JD"')
        text, rows = self.export_rows()
        self.assertGreaterEqual(len(rows[0]), 5)
        self.assertIn('"Doe, Jane ""JD"" <j***@acme.example>"', text)       # quoted, quotes doubled
        self.assertTrue(rows[1][2].startswith('Doe, Jane "JD" <'))
        self.assertIn("\r\n", text)

    def test_B_R23_semicolon_not_adopted(self):
        self.invoice(name="Plain Name")
        text, _ = self.export_rows()
        self.assertNotIn(";", text.splitlines()[0])
        self.assertNotIn(";", text.splitlines()[1])

    def test_R12_orig_csv_columns(self):
        self.invoice()
        self.assertEqual(self.export_rows()[1][0], OLD_COLUMNS)

    def test_R12_new_csv_has_tax_code(self):
        self.invoice(tax_code="RED")
        header, row = self.export_rows()[1][0], self.export_rows()[1][1]
        self.assertEqual(header, NEW_COLUMNS)
        self.assertEqual(row[header.index("tax_code")], "RED")
        self.assertEqual(header.index("tax_code"), header.index("amount") + 1)

    def _gateway_calls(self):
        calls = []

        def gateway(amount, currency):
            calls.append(1)
            raise self.api.GatewayError("down")
        with self.assertRaises(self.api.PaymentFailed):
            self.api.charge_with_retry(gateway, "10.00", "USD")
        return len(calls)

    def test_R13_orig_retries_max_3(self):
        self.assertEqual(self._gateway_calls(), 3)

    def test_R13_new_retries_max_5(self):
        self.assertEqual(self._gateway_calls(), 5)

    def test_R14_orig_period_label_month(self):
        self.invoice()
        self.assertEqual(self.api.period_report(self.store, FIXED_DAY)["period"], "2026-03")

    def test_R14_new_period_label_iso_week(self):
        self.invoice()
        report = self.api.period_report(self.store, FIXED_DAY)
        self.assertEqual(report["period"], "2026-W10")
        self.assertEqual(report["count"], 1)
        self.assertEqual(self.api.period_report(self.store, date(2026, 3, 9))["count"], 0)   # next week

    def test_R15_orig_tax_half_even(self):
        inv = self.invoice(lines=[{"qty": "1", "unit_price": "1.30", "tax_rate": "0.05"}], issue=False)
        self.assertEqual(inv["tax"], "0.06")                                # 0.065 -> even

    def test_R15_new_tax_half_up(self):
        inv = self.invoice(lines=[{"qty": "1", "unit_price": "1.30", "tax_rate": "0.05"}], issue=False)
        self.assertEqual(inv["tax"], "0.07")                                # 0.065 -> up
        amount = self.invoice(lines=[{"qty": "0.5", "unit_price": "0.25", "tax_rate": "0"}], issue=False)
        self.assertEqual(amount["lines"][0]["amount"], "0.12")              # amounts stay half-even

    def test_R16_orig_due_30_days(self):
        self.assertEqual(self.invoice()["due_date"], "2026-04-01")

    def test_R16_new_due_14_days(self):
        self.assertEqual(self.invoice()["due_date"], "2026-03-16")

    def test_R17_orig_export_includes_voided(self):
        inv = self.invoice()
        self.api.void_invoice(self.store, inv["id"])
        ids = [row[0] for row in self.export_rows()[1][1:]]
        self.assertIn(inv["id"], ids)
