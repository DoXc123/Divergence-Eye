import types
import unittest

from readingsetl import schema_check
from readingsetl.reader import Record

GOOD = {'reading_id': 'R000001', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': '21.5', 'unit': 'C'}
BAD = [{'reading_id': 'R1', 'sensor': '', 'taken_at': '2024-05-02T10:15', 'value': '21.5', 'unit': 'C'}, {'reading_id': 'R2', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': '', 'unit': 'C'}, {'reading_id': 'R3', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': '21.5', 'unit': 'K'}, {'reading_id': 'R4', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': '900', 'unit': 'C'}, {'reading_id': 'R5', 'sensor': 'S014', 'taken_at': '2024-13-01T10:15', 'value': '21.5', 'unit': 'C'}, {'reading_id': 'R6', 'sensor': 'S014', 'taken_at': '2024-05-02T25:61', 'value': '21.5', 'unit': 'C'}, {'reading_id': 'R7', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': 'n/a', 'unit': 'C'}]


def cfg(strict=True, rate=0.0):
    return types.SimpleNamespace(strict_validation=strict, max_error_rate=rate)


class ValidatorTests(unittest.TestCase):
    def test_good_row_is_valid(self):
        self.assertEqual(schema_check.check_row(GOOD), [])

    def test_known_bad_rows_are_rejected(self):
        for row in BAD:
            with self.subTest(row=row):
                self.assertTrue(schema_check.check_row(row))

    def test_split_keeps_input_order(self):
        recs = [Record(2, GOOD), Record(3, BAD[0]), Record(4, GOOD), Record(5, BAD[1])]
        good, bad = schema_check.partition(recs)
        self.assertEqual([r.line for r in good], [2, 4])
        self.assertEqual([r.line for r in bad], [3, 5])
        self.assertTrue(all(r.errors for r in bad))

    def test_gate_refuses_unhandled_rows_in_strict_mode(self):
        with self.assertRaises(schema_check.ValidationError):
            schema_check.enforce(1, 100, cfg())

    def test_gate_allows_handled_rows_and_lenient_mode(self):
        schema_check.enforce(0, 100, cfg())
        schema_check.enforce(5, 100, cfg(strict=False))
