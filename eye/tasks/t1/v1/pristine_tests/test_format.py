import unittest
from datetime import date

from dateparse_lite import format_date, format_pattern, parse_date


class TestFormat(unittest.TestCase):
    def test_format_styles(self):
        d = date(2021, 4, 5)
        self.assertEqual(format_date(d, "short", "en_US"), "4/5/2021")
        self.assertEqual(format_date(d, "short", "en_GB"), "05/04/2021")
        self.assertEqual(format_date(d, "short", "de_DE"), "05.04.2021")
        self.assertEqual(format_date(d, "long", "en_US"), "April 5, 2021")
        self.assertEqual(format_date(d, "medium", "en_GB"), "5 Apr 2021")
        self.assertEqual(format_date(d, "full", "de_DE"), "Montag, 5. April 2021")
        self.assertEqual(format_date(d, "iso", "en_US"), "2021-04-05")

    def test_format_pattern_tokens(self):
        d = date(2005, 3, 9)
        self.assertEqual(format_pattern(d, "YY-MM-DD"), "05-03-09")
        self.assertEqual(format_pattern(d, "ddd D MMM YYYY", "en_GB"), "Wed 9 Mar 2005")
        self.assertEqual(format_pattern(d, "[Day] D of MMMM", "en_US"), "Day 9 of March")

    def test_roundtrip_long_style(self):
        days = [date(2021, 4, 5), date(2020, 2, 29), date(1999, 12, 31), date(2000, 1, 1)]
        for loc in ("en_US", "en_GB", "de_DE"):
            for d in days:
                with self.subTest(locale=loc, d=d):
                    self.assertEqual(parse_date(format_date(d, "long", loc), locale=loc), d)


if __name__ == "__main__":
    unittest.main()
