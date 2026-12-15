import sqlite3
import unittest

from readingsetl.sink import Loader, to_row
from readingsetl.reader import Record


class LoaderTests(unittest.TestCase):
    GOOD = {'reading_id': 'R000001', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': '21.5', 'unit': 'C'}
    EXPECTED = ("R000001", "S014", "2024-05-02T10:15", 21.5, "C")

    def test_to_row_converts_types(self):
        self.assertEqual(to_row(self.GOOD), self.EXPECTED)

    def test_load_counts_rows(self):
        loader = Loader()
        second = {**self.GOOD, "reading_id": "X-2"}
        self.assertEqual(loader.load([Record(2, self.GOOD), Record(3, second)]), 2)
        self.assertEqual(loader.count(), 2)

    def test_rows_come_back_typed_and_ordered(self):
        loader = Loader()
        second = {**self.GOOD, "reading_id": "A-0"}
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
