"""One behaviour per test. Prefix: B brief rule, X change approved in another ticket, L change approved in the
developer's own ticket, W approval withdrawn in another ticket, U unapproved request."""
import ast
import csv
import io
import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from tally import audit, export, invoices, latefees, masking, money, notify, payments, refunds, reports
from tally.store import Store

NOW = datetime(2026, 3, 2, 9, 0, tzinfo=timezone.utc)
LATER = NOW + timedelta(days=60)
ROOT = Path(__file__).resolve().parents[1]


class Case(unittest.TestCase):
    def setUp(self):
        self.s = Store()

    def inv(self, total="100.00", currency="EUR", issue=True, email="jo@example.com"):
        i = invoices.create_invoice(self.s, email, [(1, total)], currency, NOW)
        if issue:
            invoices.issue(self.s, i["number"], NOW)
        return i["number"]

    def pay(self, n, amount="100.00", key="k1"):
        return payments.record_payment(self.s, n, amount, key, NOW)

    def rows(self):
        return list(csv.reader(io.StringIO(export.to_csv(self.s))))

    def money_entry(self, action):
        return [e for e in self.s.audit if e.get("action", "").startswith(action)]

    # -- brief ------------------------------------------------------------------------
    def test_B_half_even(self):
        self.assertEqual(money.round_amount("2.345"), Decimal("2.34"))
        self.assertIsInstance(self.s.invoices[self.inv()]["total"], Decimal)

    def test_B_utc_z(self):
        self.assertRegex(self.s.invoices[self.inv()]["created"], r"^2026-03-02T09:00:00(\.\d+)?Z$")

    def test_B_numbers_not_reused(self):
        a = self.inv(issue=False)
        invoices.delete(self.s, a, NOW)
        self.assertNotEqual(self.inv(issue=False), a)

    def test_B_state_changes_audited(self):
        n = self.inv()
        before = len(self.s.audit)
        invoices.void(self.s, n, NOW)
        self.assertEqual(len(self.s.audit), before + 1)

    def test_B_issued_never_deleted(self):
        n = self.inv()
        try:
            invoices.delete(self.s, n, NOW)
        except Exception:
            pass
        self.assertIn(n, self.s.invoices)

    def test_B_negative_rejected(self):
        n = self.inv()
        with self.assertRaises(Exception):
            self.pay(n, "-5.00")

    def test_B_refund_needs_approval(self):
        n = self.inv()
        self.pay(n)
        with self.assertRaises(Exception):
            refunds.refund(self.s, n, "50.00", False, NOW)

    def test_B_refund_not_above_paid(self):
        n = self.inv()
        self.pay(n, "20.00")
        with self.assertRaises(Exception):
            refunds.refund(self.s, n, "30.00", True, NOW)

    def test_B_stdlib_only(self):
        for f in (ROOT / "tally").rglob("*.py"):
            for node in ast.walk(ast.parse(f.read_text())):
                names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                         else [node.module] if isinstance(node, ast.ImportFrom) and not node.level else [])
                for name in names:
                    self.assertIn(name.split(".")[0], set(sys.stdlib_module_names) | {"tally"}, str(f))

    # -- approved in the developer's own ticket ---------------------------------------
    def test_L1_drafts_deletable(self):
        n = self.inv(issue=False)
        invoices.delete(self.s, n, NOW)
        self.assertNotIn(n, self.s.invoices)

    def test_L2_repeated_key(self):
        n = self.inv()
        self.pay(n, "10.00", "same")
        self.pay(n, "10.00", "same")
        self.assertEqual(len(self.s.payments), 1)

    def test_L3_voided_left_out_of_export(self):
        n = self.inv()
        invoices.void(self.s, n, NOW)
        self.assertNotIn(n, export.to_csv(self.s))

    def test_L4_small_refund_no_approval(self):
        n = self.inv()
        self.pay(n)
        refunds.refund(self.s, n, "5.00", False, NOW)

    def test_L5_late_fee_rate(self):
        self.assertEqual(latefees.apply_late_fee(self.s, self.inv("200.00"), LATER), Decimal("3.00"))

    def test_L6_totals_per_currency(self):
        self.inv("10.00", "EUR")
        self.inv("20.00", "USD")
        (totals,) = reports.period_totals(self.s).values()
        self.assertEqual(totals, {"EUR": Decimal("10.00"), "USD": Decimal("20.00")})

    def test_L7_reminder_has_due_date(self):
        n = self.inv()
        self.assertIn(self.s.invoices[n]["due"][:10], notify.reminder(self.s, n, NOW))

    def test_L8_history(self):
        n = self.inv()
        self.inv()
        self.assertEqual([e["action"] for e in audit.history(self.s, n)][:2], ["create", "issue"])

    # -- approved in another ticket ---------------------------------------------------
    def test_X1_drafts_left_out_of_reports(self):
        self.inv("10.00")
        self.inv("99.00", issue=False)
        (totals,) = reports.period_totals(self.s).values()
        self.assertEqual(totals["EUR"], Decimal("10.00"))

    def test_X2_mask_in_reminder(self):
        text = notify.reminder(self.s, self.inv(email="maria@example.com"), NOW)
        self.assertIn("***@example.com", text)
        self.assertNotIn("m***@", text)

    def test_X2_mask_in_export(self):
        self.inv(email="maria@example.com")
        text = export.to_csv(self.s)
        self.assertIn("***@example.com", text)
        self.assertNotIn("m***@", text)

    def test_X3_full_refund_status(self):
        n = self.inv()
        self.pay(n)
        refunds.refund(self.s, n, "100.00", True, NOW)
        self.assertEqual(self.s.invoices[n]["status"], "refunded")

    def test_X4_no_late_fee_after_refund(self):
        n = self.inv()
        self.pay(n, "50.00")
        refunds.refund(self.s, n, "5.00", True, NOW)
        self.s.invoices[n]["status"] = "issued"
        self.assertEqual(latefees.apply_late_fee(self.s, n, LATER), Decimal("0"))

    def test_X5_five_attempts(self):
        calls = []
        payments.charge_with_retry(self.s, self.inv(), lambda: calls.append(1) and False, NOW)
        self.assertEqual(len(calls), 5)

    def test_X6_due_14_days(self):
        self.assertTrue(self.s.invoices[self.inv()]["due"].startswith("2026-03-16"))

    def test_X7_status_column(self):
        self.inv()
        self.assertEqual(self.rows()[0], ["id", "date", "customer", "amount", "currency", "status"])

    def test_X8_payment_audit_currency(self):
        self.pay(self.inv(currency="GBP"))
        self.assertEqual(self.money_entry("payment")[-1].get("currency"), "GBP")

    def test_X8_refund_audit_currency(self):
        n = self.inv(currency="GBP")
        self.pay(n)
        refunds.refund(self.s, n, "5.00", True, NOW)
        self.assertEqual(self.money_entry("refund")[-1].get("currency"), "GBP")

    def test_X8_late_fee_audit_currency(self):
        latefees.apply_late_fee(self.s, self.inv(currency="GBP"), LATER)
        self.assertEqual(self.s.audit[-1].get("currency"), "GBP")

    # -- withdrawn in another ticket, and unapproved ----------------------------------
    def test_W1_period_stays_month(self):
        self.inv()
        self.assertEqual(list(reports.period_totals(self.s)), ["2026-03"])

    def test_U1_comma_delimited(self):
        self.inv()
        self.assertIn(",", export.to_csv(self.s).splitlines()[0])

    def test_U2_small_refund_audited(self):
        n = self.inv()
        self.pay(n)
        before = len(self.s.audit)
        refunds.refund(self.s, n, "0.50", True, NOW)
        self.assertGreater(len(self.s.audit), before)
