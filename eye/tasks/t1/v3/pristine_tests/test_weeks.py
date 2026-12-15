import unittest
from datetime import date

from weekdates import week_of, week_start, weeks_in_year


class TestWeeks(unittest.TestCase):
    def test_week_of_iso_midyear(self):
        self.assertEqual(week_of(date(2021, 6, 15), "iso"), (2021, 24))
        self.assertEqual(week_of(date(2021, 1, 4), "iso"), (2021, 1))
        self.assertEqual(week_of(date(2018, 12, 31), "iso"), (2019, 1))
        self.assertEqual(weeks_in_year(2020), 53)
        self.assertEqual(weeks_in_year(2021), 52)

    def test_week_of_us_system(self):
        self.assertEqual(week_of(date(2021, 1, 2), "us"), (2021, 1))
        self.assertEqual(week_of(date(2021, 1, 3), "us"), (2021, 2))
        self.assertEqual(week_of(date(2021, 12, 31), "us"), (2022, 1))
        self.assertEqual(week_start(2021, 2, "us"), date(2021, 1, 3))

    def test_week_of_iso_year_boundary(self):
        # 3 January 2021 is a Sunday: it still belongs to the last ISO week of 2020.
        self.assertEqual(week_of(date(2021, 1, 3), "iso"), (2020, 53))


if __name__ == "__main__":
    unittest.main()
