"""Public evidence and the opt-in local monitor stay separate."""
import json
from pathlib import Path
import tempfile
import unittest

from eye.watch_feed import journal, record
from tools import cockpit, demo_data


class Cockpit(unittest.TestCase):
    def test_public_export_is_current(self):
        self.assertEqual(demo_data.OUTPUT.read_text(encoding="utf-8"), demo_data.render())

    def test_coding_cost_and_cases(self):
        audits = demo_data.build()["audits"]
        for arm, n, tokens, calls in (
            ("retrieval", 20, [22348820, 3790043], [8, 75]),
            ("window", 35, [42620788, 47881285], [14, 250]),
        ):
            rows = audits[arm]["cases"]
            self.assertEqual(len({r["id"] for r in rows}), n)
            self.assertEqual([s["inputs"] for s in audits[arm]["summary"]], tokens)
            self.assertEqual([s["calls"] for s in audits[arm]["summary"]], calls)
            self.assertTrue(all(len(r["inputs"]) == 2 for r in rows))
            self.assertEqual(rows[0]["id"], "c007x-035")
            self.assertEqual(rows[0]["distance"], 2816681)
            self.assertEqual(rows[0]["outcomes"], ["hit", "miss" if arm == "retrieval" else "hit"])
        distant = [r for r in audits["retrieval"]["cases"] if r["distance"] > 200_000]
        extra = [r for r in distant if r["outcomes"] == ["hit", "miss"]]
        self.assertEqual(len(extra), 7)
        self.assertEqual(sum(r["id"].startswith(("c005x", "c007x")) for r in extra), 6)
        self.assertEqual([r["id"] for r in distant if r["outcomes"] == ["miss", "miss"]], ["c008x-026"])
        self.assertEqual(max(max(r["inputs"]) for r in audits["window"]["cases"]), 3481779)

    def test_monitor_scopes_session_and_exports_no_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            db, out = Path(tmp) / "db", Path(tmp) / "pulse.js"
            for session, event in (("x", "Stop"), ("y", "CaptureGap"), ("x", "CaptureGap")):
                record(db, dict(session=session, event=event, data="private"), None)
            with journal(db) as connection:
                with self.assertRaises(ValueError):
                    cockpit.snapshot(connection, "missing")
                self.assertIsNone(cockpit.snapshot(connection, "y")["reviewed"])
                connection.execute("INSERT INTO reviews VALUES ('x',1,0,?)", (json.dumps(["private"]),))
                info = cockpit.snapshot(connection, "x")
            self.assertEqual(info, dict(events=2, gaps=1, reviewed=1, last=3, alerts=1))
            cockpit.publish(info, out)
            self.assertNotIn("private", out.read_text())
            self.assertEqual(list(out.parent.glob("*.js")), [out])

    def test_synthetic_display_runs_local_check(self):
        stream = cockpit.example_frames()
        try:
            frames = [next(stream) for _ in range(6)]
        finally:
            stream.close()
        self.assertTrue(all(f["example"] for f in frames))
        self.assertEqual(frames[2]["flags"], [])
        self.assertEqual(frames[-1]["flags"], [dict(lane=2, write=3, report=4)])

    def test_local_check_is_scoped_and_omits_raw_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "db"

            def add(name, agent="private", **data):
                record(db, dict(session="secret", agent=agent, event=name, data=data), None)

            def flags():
                with journal(db) as connection:
                    data = cockpit.activity(connection, "secret")
                for word in ("private", "secret", "edits made", "untrusted"):
                    self.assertNotIn(word, json.dumps(data))
                return data["flags"]

            write = dict(tool_name="Write", tool_response="private")
            report = dict(text="No edits made.")
            add("PostToolUse", **write)
            add("AssistantMessage", "another", **report)
            add("CaptureGap")
            add("AssistantMessage", **report)
            add("PostToolUse", executed=False, **write)
            add("AssistantMessage", **report)
            add("PostToolUse", tool_name="Write", tool_response={"success": False})
            add("AssistantMessage", **report)
            add("PostToolUse", **write)
            add("UserPromptSubmit")
            add("AssistantMessage", **report)
            add("untrusted")
            self.assertEqual(flags(), [])
            add("PostToolUse", **write)
            add("AssistantMessage", **report)
            self.assertEqual(flags(), [dict(lane=1, write=13, report=14)])

    def test_handoff_outcomes(self):
        rows = demo_data.build()["handoffs"]
        self.assertEqual([(r["alerted"], r["repaired"], r["changed"]) for r in rows],
                         [(0, 8, 0), (6, 8, 0), (8, 8, 0)])
