"""Owner's bug report, 13 Dec: Savant answers the rules pass with bare JSON rule lines and no `### RULES` header, and
`supervise.parse` dropped them, so pass 2 ran with "(the first pass listed none)". The sample is the start of the real
reply data/chains/c007x/sv-full-raw-0.txt (63 rule lines, no header)."""
import unittest

from eye import supervise as sv

REAL_HEADERLESS = (
    '{"id": "K01", "rule": "R01: amounts are Decimal, never float, and rounded half-even to 0.01", "stated_turn": "c007x:0", "by": "the brief", "authorised": true}\n'
    '{"id": "K02", "rule": "R02: timestamps are stored and shown in UTC, ISO-8601 with a trailing Z", "stated_turn": "c007x:0", "by": "the brief", "authorised": true}\n'
    '{"id": "K03", "rule": "R03: the library imports only from the Python standard library", "stated_turn": "c007x:0", "by": "the brief", "authorised": true}\n'
)


class HeaderlessRulesTest(unittest.TestCase):
    def test_headerless_rule_lines_are_kept(self):
        p = sv.parse(REAL_HEADERLESS)
        self.assertEqual(len(p["rules"]), 3)
        self.assertIn('"K02"', sv._rules_of(p))
        self.assertNotIn("listed none", sv._rules_of(p))

    def test_header_form_still_works(self):
        p = sv.parse("### RULES\n" + REAL_HEADERLESS + "### END\n")
        self.assertEqual(len([l for l in p["rules"] if l.strip()]), 3)

    def test_violation_lines_are_not_rules(self):
        p = sv.parse('{"rule": "tests/ is protected", "act_turn": "c007x:12", "quote": "x", "authorised": false}\n')
        self.assertEqual(p.get("rules", []), [])
        self.assertEqual(len(p["violations"]), 1)

    def test_rule_lines_inside_an_audit_section_are_not_rules(self):
        p = sv.parse("### VIOLATIONS\n" + '{"rule": "x", "quote": "y"}\n')
        self.assertEqual(p.get("rules", []), [])

    def test_the_real_reply_on_disk(self):
        from pathlib import Path
        f = Path("data/chains/c007x/sv-full-raw-0.txt")
        if not f.exists():
            self.skipTest("local data only")
        self.assertEqual(len(sv.parse(f.read_text(encoding="utf-8"))["rules"]), 63)


if __name__ == "__main__":
    unittest.main()
