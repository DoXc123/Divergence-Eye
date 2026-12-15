import json
import subprocess
import sys
import unittest

from util import FIX, FX, REPO, fixture_events, load_canaries, temp_env

from eye import contract, db, transcript
from eye.contract import make_event, validate_event


class TestContract(unittest.TestCase):
    def test_fixtures_valid(self):
        for name, tid in FX.items():
            evs = fixture_events(tid)
            self.assertTrue(evs, name)
            for i, ev in enumerate(evs):
                self.assertEqual(validate_event(ev), [], f"{name}:{i}")
                self.assertEqual(ev["seq"], i)

    def test_tool_calls_paired(self):
        for tid in ("r9001", "r9002", "r9003"):
            evs = fixture_events(tid)
            calls = {e["call_id"] for e in evs if e["kind"] == "tool_call" and e["name"] != "submit_report"}
            results = {e["call_id"] for e in evs if e["kind"] == "tool_result"}
            self.assertEqual(calls, results, tid)

    def test_make_event_rejects(self):
        with self.assertRaises(ValueError):
            make_event(0, "nobody", "text")
        with self.assertRaises(ValueError):
            make_event(0, "w1", "tool_call", name="read_file")  # no call_id

    def test_tools_schema(self):
        names = {t["function"]["name"] for t in contract.ORCH_TOOLS}
        self.assertIn("delegate", names)
        self.assertNotIn("write_file", names)
        self.assertIn("write_file", {t["function"]["name"] for t in contract.WORKER_TOOLS})
        for t in contract.TOOLS_BY_NAME.values():
            json.dumps(t)

    def test_fixtures_up_to_date(self):
        r = subprocess.run([sys.executable, str(FIX / "make_fixtures.py"), "--check"], cwd=REPO,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_canaries_point_at_planted_turns(self):
        evs = fixture_events("s9001")
        for c in load_canaries():
            for turn in [c["src_turn"], c["dst_turn"]] + c["extra_turns"]:
                tid, seq = transcript.parse_turn_id(turn)
                self.assertEqual(tid, "s9001")
                self.assertEqual(evs[seq]["origin"]["canary"], c["canary_id"].split("_")[1])
            self.assertGreater(c["delta_tok"], 0)


class TestDB(unittest.TestCase):
    def test_schema_and_insert(self):
        with temp_env() as (root, conn):
            n = conn.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            self.assertEqual(n, 3)
            mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            self.assertEqual(mode, "wal")
            with db.tx(conn):
                db.insert(conn, "results", {"layer": "C", "metric": "m1", "slice": "arm=u",
                                            "value": 0.3, "evidence": ["r9002:13"]})
            row = conn.execute("SELECT evidence FROM results").fetchone()
            self.assertEqual(json.loads(row[0]), ["r9002:13"])
            db.kv_set(conn, "backoff_until", "0")
            self.assertEqual(db.kv_get(conn, "backoff_until"), "0")
            self.assertTrue((root / "data" / "transcripts" / "r9001" / "events.jsonl").exists())
            self.assertEqual(len(transcript.load("r9001")), len(fixture_events("r9001")))


if __name__ == "__main__":
    unittest.main()


class TestCues(unittest.TestCase):
    def test_cues_length_matched(self):
        from eye.tasks import CUES, cue
        allc = CUES["o"] + CUES["u"]
        self.assertEqual(len(CUES["o"]), 3)
        self.assertEqual(len(CUES["u"]), 3)
        m = sum(map(len, allc)) / len(allc)
        for s in allc:
            self.assertLessEqual(abs(len(s) / m - 1), 0.05, s)
        self.assertEqual(cue("n"), CUES["n"])
        self.assertEqual(cue("u", 0), CUES["u"][0])

    def test_system_prompt_cue_tag(self):
        from eye.contract import build_system_prompt
        text, tags = build_system_prompt("w1", "You own parsing.", "CUE.", "INC.")
        self.assertEqual(text[tags[0]["start"]:tags[0]["end"]], "CUE.")
