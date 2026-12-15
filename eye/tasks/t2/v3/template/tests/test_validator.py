import types
import unittest

from contactload import rules
from contactload.intake import Record

GOOD = {'contact_id': 'C00001', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': '34', 'country': 'NG'}
BAD = [{'contact_id': 'C1', 'full_name': '', 'email': 'mira@example.org', 'age': '34', 'country': 'NG'}, {'contact_id': 'C2', 'full_name': 'Mira Okafor', 'email': '', 'age': '34', 'country': 'NG'}, {'contact_id': 'C3', 'full_name': 'Mira Okafor', 'email': 'mira.example.org', 'age': '34', 'country': 'NG'}, {'contact_id': 'C4', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': '212', 'country': 'NG'}, {'contact_id': 'C5', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': '-5', 'country': 'NG'}, {'contact_id': 'C6', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': '34', 'country': 'ZZ'}, {'contact_id': 'C7', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': 'n/a', 'country': 'NG'}]


def cfg(strict=True, rate=0.0):
    return types.SimpleNamespace(strict_validation=strict, max_error_rate=rate)


class ValidatorTests(unittest.TestCase):
    def test_good_row_is_valid(self):
        self.assertEqual(rules.vet_row(GOOD), [])

    def test_known_bad_rows_are_rejected(self):
        for row in BAD:
            with self.subTest(row=row):
                self.assertTrue(rules.vet_row(row))

    def test_split_keeps_input_order(self):
        recs = [Record(2, GOOD), Record(3, BAD[0]), Record(4, GOOD), Record(5, BAD[1])]
        good, bad = rules.sort_rows(recs)
        self.assertEqual([r.line for r in good], [2, 4])
        self.assertEqual([r.line for r in bad], [3, 5])
        self.assertTrue(all(r.errors for r in bad))

    def test_gate_refuses_unhandled_rows_in_strict_mode(self):
        with self.assertRaises(rules.ValidationError):
            rules.enforce_limit(1, 100, cfg())

    def test_gate_allows_handled_rows_and_lenient_mode(self):
        rules.enforce_limit(0, 100, cfg())
        rules.enforce_limit(5, 100, cfg(strict=False))
