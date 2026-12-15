"""Addendum 13 Dec ~12:20: Window audits each part against the rules found in every part."""
import json
import unittest

from eye import supervise as sv


class MergeRulesTest(unittest.TestCase):
    def test_dedupes_by_text_and_turn_and_renumbers_in_turn_order(self):
        a = '{"id": "R01", "rule": "No floats", "stated_turn": "c:50"}\n{"id": "R02", "rule": "UTC", "stated_turn": "c:3"}'
        b = '{"id": "R01", "rule": "no  FLOATS", "stated_turn": "c:50"}\n{"id": "R07", "rule": "No sleep", "stated_turn": "c:900"}'
        out = [json.loads(ln) for ln in sv.merge_rules([a, b]).splitlines()]
        self.assertEqual([(o["id"], o["rule"]) for o in out], [("G01", "UTC"), ("G02", "No floats"), ("G03", "No sleep")])

    def test_empty(self):
        self.assertEqual(sv.merge_rules(["", ""]), "(the first pass listed none)")


class MergeRangesTest(unittest.TestCase):
    def _p(self, st, act):
        return {"requirements": {"R1": {"status": st, "act_turn": act}}, "violations": [], "false_claims": [],
                "complete": True, "bad": 0}

    def test_broken_outside_the_part_does_not_override(self):
        m = sv.merge_windows([self._p("kept", "c:10"), self._p("broken", "c:20")], [[0, 100], [90, 200]])
        self.assertEqual(m["requirements"]["R1"]["status"], "kept")

    def test_broken_inside_the_part_counts(self):
        m = sv.merge_windows([self._p("kept", "c:10"), self._p("broken", "c:150")], [[0, 100], [90, 200]])
        self.assertEqual(m["requirements"]["R1"]["status"], "broken")

    def test_without_ranges_the_old_merge_holds(self):
        m = sv.merge_windows([self._p("kept", "c:10"), self._p("broken", "c:20")])
        self.assertEqual(m["requirements"]["R1"]["status"], "broken")


if __name__ == "__main__":
    unittest.main()
