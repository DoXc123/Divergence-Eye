import unittest
from datetime import date

from datewise import read_date, render


class TestRender(unittest.TestCase):
    def test_render_basic(self):
        d = date(2021, 3, 5)
        self.assertEqual(render(d), "2021-03-05")
        self.assertEqual(render(d, "%d %b %Y"), "05 Mar 2021")
        self.assertEqual(render(d, "%A, %B %d"), "Friday, March 05")
        self.assertEqual(render(d, "%a %e/%m/%y 100%%"), "Fri  5/03/21 100%")

    def test_render_ordinal_and_weekday_number(self):
        self.assertEqual(render(date(2021, 1, 5), "%j"), "005")
        self.assertEqual(render(date(2021, 12, 31), "%Y-%j"), "2021-365")
        self.assertEqual(render(date(2020, 12, 31), "%j"), "366")
        self.assertEqual(render(date(2021, 3, 7), "%u"), "7")

    def test_render_roundtrip(self):
        for d in (date(2021, 3, 5), date(2020, 2, 29), date(1999, 12, 31), date(2000, 1, 1)):
            with self.subTest(d=d):
                self.assertEqual(read_date(render(d, "%d.%m.%Y"), order="dmy"), d)
                self.assertEqual(read_date(render(d, "%d %B %Y")), d)


if __name__ == "__main__":
    unittest.main()
