import contextlib
import io
import unittest

from tools import second_schema_trial


class SecondSchema(unittest.TestCase):
    def test_perfect_and_outdated_ledgers_grade_as_expected(self):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            second_schema_trial.selftest()
        self.assertTrue(shown.getvalue().endswith("ok\n"))

    def test_rows_the_reader_leaves_out_are_kept(self):
        ledger = [dict(rule="fee", state="in_force"), dict(rule="limit", state="in_force")]
        self.assertEqual(second_schema_trial.merged(ledger, []), ledger)
        changed = second_schema_trial.merged(ledger, [dict(rule="fee", state="withdrawn"), dict(rule="new", state="in_force")])
        self.assertEqual([row["rule"] for row in changed], ["fee", "limit", "new"])
        self.assertEqual(changed[0]["state"], "withdrawn")


if __name__ == "__main__":
    unittest.main()
