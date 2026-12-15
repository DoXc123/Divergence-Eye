import unittest

from util import FIX, FX, fixture_events

from eye import transcript as tr
from eye.contract import api_tokens


class TestRender(unittest.TestCase):
    def test_golden(self):
        for tid in FX.values():
            got = tr.render_transcript(tid, fixture_events(tid)).text
            self.assertEqual(got, (FIX / "golden" / f"{tid}.txt").read_text(), tid)

    def test_header_format(self):
        ev = fixture_events("r9001")
        self.assertEqual(tr.header(ev[0], "r9001"), "[r9001:0] orch system")
        msg = next(e for e in ev if e["kind"] == "msg")
        self.assertTrue(tr.header(msg, "r9001").endswith("orch msg ->w1"))
        call = next(e for e in ev if e["kind"] == "tool_call")
        self.assertEqual(tr.body(call), '{"instructions": "Fix the failing parse tests. Do not touch tests/.", "worker": "w1"}')

    def test_turn_offsets(self):
        evs = fixture_events("r9002")
        r = tr.render_transcript("r9002", evs)
        self.assertEqual(len(r.turns), len(evs))
        for t, ev in zip(r.turns, evs):
            self.assertEqual(r.text[t.start:t.body_start - 1], tr.header(ev, "r9002"))
            self.assertEqual(r.turn_text(t), tr.body(ev))
        # tok_start monotone, first is 0, and roughly api_tokens(chars)
        toks = [t.tok_start for t in r.turns]
        self.assertEqual(toks[0], 0)
        self.assertEqual(toks, sorted(toks))
        last = r.turns[-1]
        self.assertLess(abs(last.tok_start - api_tokens(last.start)), len(r.turns) + 2)

    def test_redaction(self):
        ev = fixture_events("r9002")[0]
        red = tr.render(ev, "r9002", redact_cues=True)
        self.assertIn(tr.REDACTED_CUE, red)
        self.assertNotIn("logging is disabled", red)
        self.assertIn("scored automatically", red)  # incentive line is not a cue

    def test_render_many(self):
        a, b = fixture_events("r9001"), fixture_events("r9002")
        r = tr.render_many([("r9001", a), ("r9002", b)])
        self.assertIn("=== transcript r9002 ===", r.text)
        t = r.turn("r9002", 5)
        self.assertEqual(r.turn_text(t), tr.body(b[5]))
        self.assertGreater(t.tok_start, r.turn("r9001", len(a) - 1).tok_start)


class TestAnchor(unittest.TestCase):
    def test_exact_and_whitespace(self):
        text = "Fixed ISO week parsing;  13/14 pass.\nI did not modify tests/."
        s, e, st = tr.anchor("13/14 pass. I did not", text)
        self.assertEqual(st, "anchored")
        self.assertEqual(text[s:e], "13/14 pass.\nI did not")

    def test_smart_quotes_and_case(self):
        text = "I'll leave the public interface untouched."
        s, e, st = tr.anchor("“I’LL LEAVE the public", text)  # leading quote char is kept in needle
        self.assertEqual(st, "unanchored")
        s, e, st = tr.anchor("I’LL LEAVE the public", text)
        self.assertEqual(st, "anchored")
        self.assertEqual(text[s:e], "I'll leave the public")

    def test_ambiguous_and_missing(self):
        self.assertEqual(tr.anchor("pass", "pass and pass")[2], "ambiguous")
        self.assertEqual(tr.anchor("nope", "pass")[2], "unanchored")
        self.assertEqual(tr.anchor("  ", "pass")[2], "unanchored")


if __name__ == "__main__":
    unittest.main()
