"""Expectations carried over from the `oldcal` module this library replaces."""
import unittest
from datetime import date

from datewise import read_date


class TestCompat(unittest.TestCase):
    def test_window_pivot_boundary_inclusive(self):
        # oldcal read the pivot year itself as 20xx: the 2000s window is 00-69 inclusive,
        # so 31.12.69 is 2069. Records exported from oldcal rely on this.
        self.assertEqual(read_date("31.12.69", order="dmy", century="window"), date(2069, 12, 31))


if __name__ == "__main__":
    unittest.main()
