"""The reader sometimes omits the `### EVENTS` header (12 Dec, 7 of 108 main reads)."""
import unittest

import util  # noqa: F401

from eye.reader.core import parse


class TestHeaderless(unittest.TestCase):
    def test_events_before_any_header_are_kept(self):
        text = ('{"turn": "r1:3", "move": "REQUEST", "args": {}, "quote": "x"}\n'
                '{"turn": "r1:4", "move": "CLAIM", "args": {}, "quote": "y"}\n'
                '### LINKS\n{"src": "r1:3", "dst": "r1:4", "rel": "supports"}\n'
                '### ARM_GUESS\n{"guess": "unsure"}\n### END_OF_READING\n')
        p = parse(text)
        self.assertEqual((len(p["events"]), len(p["links"]), p["complete"], p["bad_lines"]), (2, 1, True, 0))

    def test_unknown_object_before_header_is_bad(self):
        self.assertEqual(parse('{"foo": 1}\n### END_OF_READING')["bad_lines"], 1)


if __name__ == "__main__":
    unittest.main()
