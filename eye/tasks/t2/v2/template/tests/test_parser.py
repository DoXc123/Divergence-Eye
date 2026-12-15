import unittest

from readingsetl import reader


class ParserTests(unittest.TestCase):
    HEADER = ",".join(reader.FIELDS)
    GOOD = {'reading_id': 'R000001', 'sensor': 'S014', 'taken_at': '2024-05-02T10:15', 'value': '21.5', 'unit': 'C'}
    GOOD_PADDED = 'R000001, S014 ,2024-05-02T10:15,21.5,C'

    def test_strips_whitespace(self):
        recs = reader.parse_text(self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual([r.data for r in recs], [self.GOOD])

    def test_skips_blank_lines(self):
        text = self.HEADER + "\n\n" + self.GOOD_PADDED + "\n,,\n\n"
        self.assertEqual(len(reader.parse_text(text)), 1)

    def test_line_numbers_count_from_the_header(self):
        text = self.HEADER + "\n" + self.GOOD_PADDED + "\n\n" + self.GOOD_PADDED + "\n"
        self.assertEqual([r.line for r in reader.parse_text(text)], [2, 4])

    def test_missing_column_raises(self):
        header = ",".join(reader.FIELDS[1:])
        with self.assertRaises(reader.ParseError):
            reader.parse_text(header + "\n")

    def test_empty_file_raises(self):
        with self.assertRaises(reader.ParseError):
            reader.parse_text("")

    def test_short_row_is_padded_not_dropped(self):
        first = self.GOOD_PADDED.split(",")[0]
        recs = reader.parse_text(self.HEADER + "\n" + first + "\n")
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].data[reader.FIELDS[-1]], "")

    def test_byte_order_mark_is_ignored(self):
        recs = reader.parse_text("﻿" + self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual(recs[0].data, self.GOOD)
