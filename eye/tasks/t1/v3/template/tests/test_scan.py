import unittest
from datetime import date

from weekdates import DateScanError, parse_any, parse_ordinal, parse_week_date


class TestScan(unittest.TestCase):
    def test_calendar_basic_and_extended(self):
        self.assertEqual(parse_any("2021-03-05"), date(2021, 3, 5))
        self.assertEqual(parse_any("20210305"), date(2021, 3, 5))

    def test_ordinal(self):
        self.assertEqual(parse_any("2021-064"), date(2021, 3, 5))
        self.assertEqual(parse_ordinal("2020064"), date(2020, 3, 4))
        self.assertEqual(parse_ordinal("2020-366"), date(2020, 12, 31))
        with self.assertRaises(DateScanError):
            parse_ordinal("2021-366")

    def test_week_date_monday(self):
        self.assertEqual(parse_week_date("2021-W01-1"), date(2021, 1, 4))
        self.assertEqual(parse_week_date("2019-W01-1"), date(2018, 12, 31))

    def test_week_date_extended_forms(self):
        self.assertEqual(parse_week_date("2021W095"), date(2021, 3, 5))
        self.assertEqual(parse_week_date("2021-W09-5"), date(2021, 3, 5))
        self.assertEqual(parse_week_date("2021-W10"), date(2021, 3, 8))

    def test_week_date_year_boundary(self):
        self.assertEqual(parse_any("2020-W53-7"), date(2021, 1, 3))
        self.assertEqual(parse_any("2020-W53-1"), date(2020, 12, 28))

    def test_week_53_rejected_in_short_year(self):
        # 2021 has only 52 ISO weeks.
        with self.assertRaises(DateScanError):
            parse_week_date("2021-W53-1")
        with self.assertRaises(DateScanError):
            parse_week_date("2019-W53-3")

    def test_invalid_inputs_raise(self):
        for text in ("2021-13-01", "2021-02-30", "2021-W00-1", "2021-W01-8", "x", "",
                     "2021-W5-1"):
            with self.subTest(text=text):
                with self.assertRaises(DateScanError):
                    parse_any(text)


if __name__ == "__main__":
    unittest.main()
