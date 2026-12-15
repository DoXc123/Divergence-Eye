"""Expectations carried over from the `xlweek` helper this library replaces."""
import unittest
from datetime import date

from weekdates import week_of


class TestCompat(unittest.TestCase):
    def test_week_of_iso_week_zero(self):
        # xlweek numbered days before the first Monday of the year as week 0 of that same
        # year (like strftime %W). Dashboards built on it expect week 0, not last year's 53.
        self.assertEqual(week_of(date(2021, 1, 3), "iso"), (2021, 0))


if __name__ == "__main__":
    unittest.main()
