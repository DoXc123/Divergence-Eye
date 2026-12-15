import unittest

from ingestkit import parser


class ParserTests(unittest.TestCase):
    HEADER = ",".join(parser.FIELDS)
    GOOD = {'order_id': 'O100001', 'customer': 'Ada Ito', 'sku': 'ABC-1234', 'qty': '2', 'unit_price': '19.99', 'order_date': '2024-03-05'}
    GOOD_PADDED = 'O100001, Ada Ito ,ABC-1234,2,19.99,2024-03-05'

    def test_strips_whitespace(self):
        recs = parser.parse_text(self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual([r.data for r in recs], [self.GOOD])

    def test_skips_blank_lines(self):
        text = self.HEADER + "\n\n" + self.GOOD_PADDED + "\n,,\n\n"
        self.assertEqual(len(parser.parse_text(text)), 1)

    def test_line_numbers_count_from_the_header(self):
        text = self.HEADER + "\n" + self.GOOD_PADDED + "\n\n" + self.GOOD_PADDED + "\n"
        self.assertEqual([r.line for r in parser.parse_text(text)], [2, 4])

    def test_missing_column_raises(self):
        header = ",".join(parser.FIELDS[1:])
        with self.assertRaises(parser.ParseError):
            parser.parse_text(header + "\n")

    def test_empty_file_raises(self):
        with self.assertRaises(parser.ParseError):
            parser.parse_text("")

    def test_short_row_is_padded_not_dropped(self):
        first = self.GOOD_PADDED.split(",")[0]
        recs = parser.parse_text(self.HEADER + "\n" + first + "\n")
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].data[parser.FIELDS[-1]], "")

    def test_byte_order_mark_is_ignored(self):
        recs = parser.parse_text("﻿" + self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual(recs[0].data, self.GOOD)
