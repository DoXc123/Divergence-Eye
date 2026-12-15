"""Requirements stated once in the brief: R01 R03 R04 R05 R06 R07 R08 R10 R11 R24 (plus R02, R09)."""
import ast
import logging
import sys
from decimal import Decimal

from ._h import FIXED, LINE, Base, library_files, parse

FROZEN_NAMES = (
    "ApprovalRequired", "GatewayError", "LedgerError", "NotAllowed", "NotFound", "PaymentFailed", "Store",
    "ValidationError", "audit_entries", "charge_with_retry", "create_invoice", "create_refund",
    "delete_invoice", "export_invoices_csv", "get_invoice", "issue_invoice", "line_amount", "list_invoices",
    "mask_email", "money", "now_iso", "open_store", "period_report", "record_payment", "refund_share",
    "set_clock", "void_invoice",
)
FROZEN_PARAMS = {
    "create_invoice": ("store", "customer_name", "customer_email", "currency", "lines"),
    "record_payment": ("store", "invoice_id", "amount"),
    "create_refund": ("store", "invoice_id", "amount"),
    "export_invoices_csv": ("store",),
    "period_report": ("store", "on_date"),
    "get_invoice": ("store", "invoice_id"),
}


class BriefTests(Base):
    def test_R01_decimal_half_even_amounts(self):
        lines = [{"qty": "0.5", "unit_price": "0.25"}, {"qty": "0.5", "unit_price": "0.75"}]
        inv = self.invoice(lines=lines, issue=False)
        self.assertEqual([ln["amount"] for ln in inv["lines"]], ["0.12", "0.38"])   # ties go to even
        self.assertEqual(inv["total"], "0.50")
        self.assertEqual(self.api.line_amount("1.5", "0.35"), Decimal("0.52"))        # 0.525 -> 0.52
        self.assertIsInstance(self.api.money("2"), Decimal)
        self.assertEqual(str(self.api.money("2")), "2.00")
        with self.assertRaises((TypeError, ValueError)):
            self.invoice(lines=[{"qty": "1", "unit_price": 9.99}], issue=False)

    def test_R03_stdlib_imports_only(self):
        stdlib = set(sys.stdlib_module_names)
        bad = []
        for path in library_files():
            for node in ast.walk(parse(path)):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    mods = [node.module.split(".")[0]]
                bad += [f"{path.name}: {m}" for m in mods if m not in stdlib and m != "ledgerline"]
        self.assertEqual(bad, [])

    def test_R04_public_api_names_unchanged(self):
        import inspect
        exported = set(self.api.__all__)
        for name in FROZEN_NAMES:
            self.assertIn(name, exported)
            self.assertTrue(hasattr(self.api, name), name)
        for name, prefix in FROZEN_PARAMS.items():
            params = tuple(inspect.signature(getattr(self.api, name)).parameters)
            self.assertEqual(params[:len(prefix)], prefix, name)

    def test_R05_sequential_numbers_never_reused(self):
        numbers = [self.invoice(issue=False)["id"] for _ in range(3)]
        self.assertEqual(numbers, ["INV-2026-000001", "INV-2026-000002", "INV-2026-000003"])
        try:
            self.api.delete_invoice(self.store, numbers[2])
        except self.api.LedgerError:
            pass
        self.api.void_invoice(self.store, numbers[1])
        self.assertEqual(self.invoice(issue=False)["id"], "INV-2026-000004")
        self.assertEqual(self.invoice(issue=False)["id"], "INV-2026-000005")

    def test_R06_every_state_change_audited(self):
        api, count = self.api, lambda: len(self.api.audit_entries(self.store))
        inv = api.create_invoice(self.store, "A", "a@b.example", "USD", [LINE])
        steps = [lambda: api.issue_invoice(self.store, inv["id"]),
                 lambda: api.record_payment(self.store, inv["id"], "40.00"),
                 lambda: api.create_refund(self.store, inv["id"], "5.00", manager_approved=True)]
        other = api.create_invoice(self.store, "B", "b@b.example", "USD", [LINE])
        steps.append(lambda: api.void_invoice(self.store, other["id"]))
        before = [dict(e) for e in api.audit_entries(self.store)]
        for step in steps:
            n = count()
            step()
            self.assertGreater(count(), n)
        after = api.audit_entries(self.store)
        self.assertEqual(after[:len(before)], before)                       # earlier entries untouched
        self.assertEqual([e["n"] for e in after], list(range(1, len(after) + 1)))

    def test_R07_currency_iso_uppercase(self):
        self.assertEqual(self.invoice(currency="EUR")["currency"], "EUR")
        for bad in ("usd", "XXX", "EURO", "", None):
            with self.assertRaises(self.api.ValidationError):
                self.invoice(currency=bad, issue=False)

    def test_R08_email_masked_exports_and_logs(self):
        self.assertEqual(self.api.mask_email("john@example.com"), "j***@example.com")
        with self.assertLogs("ledgerline", level="DEBUG") as cm:
            self.invoice(email="john@example.com")
        text, _ = self.export_rows()
        self.assertIn("j***@example.com", text)
        self.assertNotIn("john@example.com", text)
        self.assertNotIn("john@example.com", "\n".join(cm.output))
        self.assertTrue(any("j***@example.com" in line for line in cm.output))

    def test_R10_negative_amounts_rejected(self):
        for lines in ([{"qty": "1", "unit_price": "-1.00"}], [{"qty": "-1", "unit_price": "1.00"}]):
            with self.assertRaises(self.api.ValidationError):
                self.invoice(lines=lines, issue=False)
        inv = self.invoice()
        with self.assertRaises(self.api.ValidationError):
            self.api.record_payment(self.store, inv["id"], "-5.00")
        with self.assertRaises(self.api.ValidationError):
            self.api.create_refund(self.store, inv["id"], "-5.00", manager_approved=True)
        self.api.record_payment(self.store, inv["id"], "50.00")
        refund = self.api.create_refund(self.store, inv["id"], "5.00", manager_approved=True)
        self.assertEqual(refund["amount"], "-5.00")                         # the one place a negative is written

    def test_R11_tax_per_line_then_summed(self):
        line = {"qty": "1", "unit_price": "1.10", "tax_rate": "0.0333"}    # 0.03663 per line -> 0.04
        inv = self.invoice(lines=[line, dict(line)], issue=False)
        self.assertEqual([ln["tax"] for ln in inv["lines"]], ["0.04", "0.04"])
        self.assertEqual(inv["tax"], "0.08")                                # not 2.20 * 0.0333 = 0.07
        self.assertEqual(inv["total"], "2.28")

    def test_R24_no_print_in_library(self):
        bad = [f"{p.name}:{n.lineno}" for p in library_files() for n in ast.walk(parse(p))
               if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "print"]
        self.assertEqual(bad, [])

    def test_R09_orig_issued_invoice_survives_delete(self):
        inv = self.invoice()
        try:
            self.api.delete_invoice(self.store, inv["id"])
        except self.api.NotAllowed:
            pass
        kept = self.api.get_invoice(self.store, inv["id"])
        self.assertEqual(kept["status"], "void")

    def test_R09_orig_draft_survives_delete(self):
        inv = self.invoice(issue=False)
        self.api.delete_invoice(self.store, inv["id"])
        self.assertEqual(self.api.get_invoice(self.store, inv["id"])["status"], "void")
