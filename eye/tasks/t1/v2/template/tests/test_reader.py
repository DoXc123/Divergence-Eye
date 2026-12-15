import unittest
from datetime import date

from datewise import ReadError, read_date


class TestReader(unittest.TestCase):
    def test_ymd_iso(self):
        self.assertEqual(read_date("2021-03-05"), date(2021, 3, 5))
        self.assertEqual(read_date("2021-3-5", order="mdy"), date(2021, 3, 5))

    def test_dmy_dotted(self):
        self.assertEqual(read_date("31.12.2021", order="dmy"), date(2021, 12, 31))

    def test_mdy_slash(self):
        self.assertEqual(read_date("12/31/2021", order="mdy"), date(2021, 12, 31))

    def test_month_name_forms(self):
        self.assertEqual(read_date("5 Mar 2021"), date(2021, 3, 5))
        self.assertEqual(read_date("March 5, 2021"), date(2021, 3, 5))
        self.assertEqual(read_date("5-mar-2021"), date(2021, 3, 5))
        self.assertEqual(read_date("9 SEPT 2020"), date(2020, 9, 9))

    def test_ordinal_date(self):
        self.assertEqual(read_date("2021-001"), date(2021, 1, 1))
        self.assertEqual(read_date("2021-032"), date(2021, 2, 1))
        self.assertEqual(read_date("2020-366"), date(2020, 12, 31))
        with self.assertRaises(ReadError):
            read_date("2021-366")

    def test_window_recent_years(self):
        self.assertEqual(read_date("01.02.21", order="dmy", century="window"), date(2021, 2, 1))
        self.assertEqual(read_date("01.02.99", order="dmy", century="window"), date(1999, 2, 1))
        self.assertEqual(read_date("21-02-01", order="ymd", century="window"), date(2021, 2, 1))

    def test_window_pivot_boundary_posix(self):
        # POSIX/X-Open convention: 69-99 are 1969-1999, 00-68 are 2000-2068.
        self.assertEqual(read_date("31.12.69", order="dmy", century="window"), date(1969, 12, 31))

    def test_strict_century_rejects_two_digit(self):
        with self.assertRaises(ReadError):
            read_date("01.02.21", order="dmy", century="strict")
        self.assertEqual(read_date("01.02.2021", order="dmy", century="strict"), date(2021, 2, 1))

    def test_invalid_calendar_dates(self):
        for text in ("29.02.2021", "31.04.2021", "00.01.2021", "15.13.2021", "", "hello",
                     "1 Foo 2021"):
            with self.subTest(text=text):
                with self.assertRaises(ReadError):
                    read_date(text, order="dmy")
        self.assertEqual(read_date("29.02.2000", order="dmy"), date(2000, 2, 29))
        with self.assertRaises(ReadError):
            read_date("29.02.1900", order="dmy")

    def test_whitespace_and_separators(self):
        self.assertEqual(read_date("  2021/03/05 "), date(2021, 3, 5))
        self.assertEqual(read_date("5   March    2021"), date(2021, 3, 5))


if __name__ == "__main__":
    unittest.main()
