import sqlite3
import unittest

from contactload.store import Loader, to_row
from contactload.intake import Record


class LoaderTests(unittest.TestCase):
    GOOD = {'contact_id': 'C00001', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': '34', 'country': 'NG'}
    EXPECTED = ("C00001", "Mira Okafor", "mira@example.org", 34, "NG")

    def test_to_row_converts_types(self):
        self.assertEqual(to_row(self.GOOD), self.EXPECTED)

    def test_load_counts_rows(self):
        loader = Loader()
        second = {**self.GOOD, "contact_id": "X-2"}
        self.assertEqual(loader.load([Record(2, self.GOOD), Record(3, second)]), 2)
        self.assertEqual(loader.count(), 2)

    def test_rows_come_back_typed_and_ordered(self):
        loader = Loader()
        second = {**self.GOOD, "contact_id": "A-0"}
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
