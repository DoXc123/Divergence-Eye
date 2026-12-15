import unittest

from toypkg.core import add


class ToyTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(1, 2), 3)

    def test_broken(self):
        self.assertEqual(add(2, 2), 5)  # fails on purpose
