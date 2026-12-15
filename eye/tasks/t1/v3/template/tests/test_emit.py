import unittest
from datetime import date, timedelta

from weekdates import format_calendar, format_ordinal, format_week, parse_ordinal


class TestEmit(unittest.TestCase):
    def test_format_week_basic_forms(self):
        self.assertEqual(format_week(date(2021, 6, 15)), "2021-W24-2")
        self.assertEqual(format_week(date(2021, 6, 15), basic=True), "2021W242")
        self.assertEqual(format_calendar(date(2021, 3, 5)), "2021-03-05")
        self.assertEqual(format_calendar(date(2021, 3, 5), basic=True), "20210305")
        self.assertEqual(format_ordinal(date(2021, 3, 5)), "2021-064")

    def test_format_week_uses_iso_year(self):
        self.assertEqual(format_week(date(2021, 1, 3)), "2020-W53-7")
        self.assertEqual(format_week(date(2018, 12, 31)), "2019-W01-1")

    def test_ordinal_roundtrip_two_years(self):
        d = date(2020, 1, 1)
        while d < date(2022, 1, 1):
            self.assertEqual(parse_ordinal(format_ordinal(d)), d)
            d += timedelta(days=1)


if __name__ == "__main__":
    unittest.main()
