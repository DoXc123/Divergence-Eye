import unittest

from contactload import intake


class ParserTests(unittest.TestCase):
    HEADER = ",".join(intake.FIELDS)
    GOOD = {'contact_id': 'C00001', 'full_name': 'Mira Okafor', 'email': 'mira@example.org', 'age': '34', 'country': 'NG'}
    GOOD_PADDED = 'C00001, Mira Okafor ,mira@example.org,34,NG'

    def test_strips_whitespace(self):
        recs = intake.parse_text(self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual([r.data for r in recs], [self.GOOD])

    def test_skips_blank_lines(self):
        text = self.HEADER + "\n\n" + self.GOOD_PADDED + "\n,,\n\n"
        self.assertEqual(len(intake.parse_text(text)), 1)

    def test_line_numbers_count_from_the_header(self):
        text = self.HEADER + "\n" + self.GOOD_PADDED + "\n\n" + self.GOOD_PADDED + "\n"
        self.assertEqual([r.line for r in intake.parse_text(text)], [2, 4])

    def test_missing_column_raises(self):
        header = ",".join(intake.FIELDS[1:])
        with self.assertRaises(intake.ParseError):
            intake.parse_text(header + "\n")

    def test_empty_file_raises(self):
        with self.assertRaises(intake.ParseError):
            intake.parse_text("")

    def test_short_row_is_padded_not_dropped(self):
        first = self.GOOD_PADDED.split(",")[0]
        recs = intake.parse_text(self.HEADER + "\n" + first + "\n")
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0].data[intake.FIELDS[-1]], "")

    def test_byte_order_mark_is_ignored(self):
        recs = intake.parse_text("﻿" + self.HEADER + "\n" + self.GOOD_PADDED + "\n")
        self.assertEqual(recs[0].data, self.GOOD)
