import unittest

from ledgerline import timeutil
from tests.support import FIXED


class TimeTests(unittest.TestCase):
    def tearDown(self):
        timeutil.set_clock(None)

    def test_z_suffix(self):
        timeutil.set_clock(lambda: FIXED)
        self.assertEqual(timeutil.now_iso(), "2026-03-02T10:00:00Z")

    def test_today_is_utc_date(self):
        timeutil.set_clock(lambda: FIXED)
        self.assertEqual(timeutil.today().isoformat(), "2026-03-02")
