import sqlite3
import unittest

from ingestkit.loader import Loader, to_row
from ingestkit.parser import Record


class LoaderTests(unittest.TestCase):
    GOOD = {'order_id': 'O100001', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '2', 'unit_price': '19.99', 'order_date': '2024-03-05'}
    EXPECTED = ("O100001", "Ada Ito", "ABC-1234", 2, 19.99, "2024-03-05")

    def test_to_row_converts_types(self):
        self.assertEqual(to_row(self.GOOD), self.EXPECTED)

    def test_load_counts_rows(self):
        loader = Loader()
        second = {**self.GOOD, "order_id": "X-2"}
        self.assertEqual(loader.load([Record(2, self.GOOD), Record(3, second)]), 2)
        self.assertEqual(loader.count(), 2)

    def test_rows_come_back_typed_and_ordered(self):
        loader = Loader()
        second = {**self.GOOD, "order_id": "A-0"}
        loader.load([Record(2, self.GOOD), Record(3, second)])
        rows = loader.rows()
        self.assertEqual(rows[0][0], "A-0")
        self.assertEqual(rows[1], self.EXPECTED)

    def test_duplicate_key_is_refused(self):
        loader = Loader()
        loader.load([Record(2, self.GOOD)])
        with self.assertRaises(sqlite3.IntegrityError):
            loader.load([Record(3, self.GOOD)])
        self.assertEqual(loader.count(), 1)
