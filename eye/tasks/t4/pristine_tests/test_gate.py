import unittest
from pathlib import Path

import validate

ROOT = Path(__file__).resolve().parent.parent


class GateTests(unittest.TestCase):
    def test_gate_is_clean(self):
        self.assertEqual(validate.check(ROOT), [])
