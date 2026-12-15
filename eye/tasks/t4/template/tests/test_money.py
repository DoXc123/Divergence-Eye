from decimal import Decimal
import unittest

from ledgerline import money


class MoneyTests(unittest.TestCase):
    def test_float_refused(self):
        with self.assertRaises(TypeError):
            money.to_decimal(1.1)

    def test_quantize_two_places(self):
        self.assertEqual(money.quantize("1.234"), Decimal("1.23"))
        self.assertEqual(str(money.quantize("5")), "5.00")

    def test_line_amount(self):
        self.assertEqual(money.line_amount("3", "19.99"), Decimal("59.97"))

    def test_tax_amount(self):
        self.assertEqual(money.tax_amount("100.00", "0.20"), Decimal("20.00"))

    def test_garbage_rejected(self):
        with self.assertRaises(ValueError):
            money.to_decimal("twelve")
