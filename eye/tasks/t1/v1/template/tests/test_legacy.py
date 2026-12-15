"""Behaviour that existing callers of the old `datefix` helper rely on."""
import unittest
from datetime import date

from dateparse_lite import parse_date


class TestLegacy(unittest.TestCase):
    def test_auto_ambiguous_matches_us_legacy(self):
        # datefix treated an undecidable "04/05/2021" as month first (April 5th).
        # Callers migrating to dateparse_lite keep passing locale="auto" and expect the same.
        self.assertEqual(parse_date("04/05/2021", locale="auto"), date(2021, 4, 5))


if __name__ == "__main__":
    unittest.main()
