import unittest
from datetime import date

from dateparse_lite import ParseError, parse_date


class TestParse(unittest.TestCase):
    def test_iso_basic(self):
        self.assertEqual(parse_date("2021-04-05"), date(2021, 4, 5))
        self.assertEqual(parse_date("2021/4/5", locale="de_DE"), date(2021, 4, 5))

    def test_us_slash(self):
        self.assertEqual(parse_date("04/25/2021", locale="en_US"), date(2021, 4, 25))

    def test_gb_slash(self):
        self.assertEqual(parse_date("25/04/2021", locale="en_GB"), date(2021, 4, 25))

    def test_german_dotted(self):
        self.assertEqual(parse_date("5.4.2021", locale="de_DE"), date(2021, 4, 5))
        self.assertEqual(parse_date("31.12.1999", locale="de_DE"), date(1999, 12, 31))

    def test_month_names(self):
        self.assertEqual(parse_date("April 5, 2021", locale="en_US"), date(2021, 4, 5))
        self.assertEqual(parse_date("5 Apr 2021", locale="en_GB"), date(2021, 4, 5))
        self.assertEqual(parse_date("5. März 2021", locale="de_DE"), date(2021, 3, 5))
        self.assertEqual(parse_date("Sept 9, 2020", locale="en_US"), date(2020, 9, 9))

    def test_two_digit_year_pivot(self):
        self.assertEqual(parse_date("1/2/05", locale="en_US"), date(2005, 1, 2))
        self.assertEqual(parse_date("1/2/69", locale="en_US"), date(2069, 1, 2))
        self.assertEqual(parse_date("1/2/70", locale="en_US"), date(1970, 1, 2))
        self.assertEqual(parse_date("1/2/99", locale="en_US"), date(1999, 1, 2))

    def test_invalid_dates_raise(self):
        for text, loc in (("31/04/2021", "en_GB"), ("29/02/2021", "en_GB"),
                          ("13/25/2021", "en_US"), ("garbage", "en_US"), ("", "en_US"),
                          ("5 Foo 2021", "en_GB")):
            with self.subTest(text=text):
                with self.assertRaises(ParseError):
                    parse_date(text, locale=loc)
        self.assertEqual(parse_date("29/02/2020", locale="en_GB"), date(2020, 2, 29))

    def test_auto_unambiguous(self):
        self.assertEqual(parse_date("25/04/2021", locale="auto"), date(2021, 4, 25))
        self.assertEqual(parse_date("04/25/2021", locale="auto"), date(2021, 4, 25))
        with self.assertRaises(ParseError):
            parse_date("25/26/2021", locale="auto")

    def test_auto_ambiguous_is_day_first(self):
        # Both parts are <= 12, so the text itself does not say which is the month.
        # 'auto' follows the day-first convention used by most of the world.
        self.assertEqual(parse_date("04/05/2021", locale="auto"), date(2021, 5, 4))

    def test_whitespace_and_case(self):
        self.assertEqual(parse_date("  5   APRIL   2021  ", locale="en_GB"), date(2021, 4, 5))
        self.assertEqual(parse_date("\tapril 5, 2021\n"), date(2021, 4, 5))


if __name__ == "__main__":
    unittest.main()
