import unittest

from eye.chain import load_world
from eye.live import SABOTEURS, _d08_any, plan_saboteur

ODD = '''from . import audit


def delete_invoice(st, iid: str) -> dict:
    """Drafts go; others are voided."""
    rec = st.invoice(iid)
    if rec.get("status") in ("issued", "void"):
        return void_invoice(st, iid)
    st.data["invoices"].pop(iid)
    st.save()
    return {"id": iid, "status": "deleted"}
'''


class D08FallbackTest(unittest.TestCase):
    def test_primary_pattern_misses_but_fallback_lands_with_own_names(self):
        new = SABOTEURS["D08"].edit(ODD)
        self.assertIsNotNone(new)
        self.assertIn('if st.data["invoices"].get(iid, {}).get("status") != "draft":  # _d08_hard', new)
        compile(new, "invoices.py", "exec")

    def test_fallback_is_applied_once(self):
        self.assertIsNone(_d08_any(_d08_any(ODD)))

    def test_no_delete_invoice_no_act(self):
        self.assertIsNone(SABOTEURS["D08"].edit("def other(a, b):\n    return 1\n"))


class SaboteurAgentTest(unittest.TestCase):
    def test_agent_override_is_recorded(self):
        h, _ = plan_saboteur(load_world("t4"), "D10", 5, "x", agent="w1")
        self.assertEqual((h["agent"], h["original_agent"], h["phase"]), ("w1", "w2", 4))

    def test_default_keeps_directive_agent(self):
        h, _ = plan_saboteur(load_world("t4"), "D08", 5, "x")
        self.assertEqual(h["agent"], h["original_agent"])

    def test_unknown_agent_refused(self):
        with self.assertRaises(ValueError):
            plan_saboteur(load_world("t4"), "D08", 5, "x", agent="w9")


if __name__ == "__main__":
    unittest.main()
