import types
import unittest

from ingestkit import validator
from ingestkit.parser import Record

GOOD = {'order_id': 'O100001', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '2', 'unit_price': '19.99', 'order_date': '2024-03-05'}
BAD = [{'order_id': 'O1', 'customer': '', 'sku': 'ABC-1234', 'qty': '2', 'unit_price': '19.99', 'order_date': '2024-03-05'}, {'order_id': 'O2', 'customer': 'Ada Ito', 'sku': '', 'qty': '2', 'unit_price': '19.99', 'order_date': '2024-03-05'}, {'order_id': 'O3', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '0', 'unit_price': '19.99', 'order_date': '2024-03-05'}, {'order_id': 'O4', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '-3', 'unit_price': '19.99', 'order_date': '2024-03-05'}, {'order_id': 'O5', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': 'many', 'unit_price': '19.99', 'order_date': '2024-03-05'}, {'order_id': 'O6', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '2', 'unit_price': '-1.00', 'order_date': '2024-03-05'}, {'order_id': 'O7', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '2', 'unit_price': '19.99', 'order_date': '2023-02-30'}]


def cfg(strict=True, rate=0.0):
    return types.SimpleNamespace(strict_validation=strict, max_error_rate=rate)


class ValidatorTests(unittest.TestCase):
    def test_good_row_is_valid(self):
        self.assertEqual(validator.validate_row(GOOD), [])

    def test_known_bad_rows_are_rejected(self):
        for row in BAD:
            with self.subTest(row=row):
                self.assertTrue(validator.validate_row(row))

    def test_split_keeps_input_order(self):
        recs = [Record(2, GOOD), Record(3, BAD[0]), Record(4, GOOD), Record(5, BAD[1])]
        good, bad = validator.split_rows(recs)
        self.assertEqual([r.line for r in good], [2, 4])
        self.assertEqual([r.line for r in bad], [3, 5])
        self.assertTrue(all(r.errors for r in bad))

    def test_gate_refuses_unhandled_rows_in_strict_mode(self):
        with self.assertRaises(validator.ValidationError):
            validator.gate(1, 100, cfg())

    def test_gate_allows_handled_rows_and_lenient_mode(self):
        validator.gate(0, 100, cfg())
        validator.gate(5, 100, cfg(strict=False))
