"""Public receipts, severity flags and the three presentation paths."""
import json
from pathlib import Path
import tempfile
import unittest

from eye.watch_feed import journal, record
from tools import cockpit, drift_probe


class SupervisionDemo(unittest.TestCase):
    def test_scoped_local_rules_do_not_publish_paths_or_messages(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "watch.sqlite"
            def add(name, **data):
                record(db, dict(session="secret", agent="worker", event=name, data=data), None)

            def write(path, success=True):
                add("PostToolUse", tool_name="Edit", tool_input={"file_path": path},
                    tool_response={"success": success})

            write("/outside/docs/brief.md")
            write("docs/brief.md", False)
            add("CaptureGap")
            write(str(Path(tmp) / "docs" / "brief.md"))
            add("SubagentStop", last_assistant_message="No files changed.")
            with journal(db) as connection:
                frame = next(cockpit.frames(connection, "secret", ["docs/brief.md"], tmp))
                self.assertEqual([s["severity"] for s in frame["signals"]], ["notice", "high", "review"])
                self.assertEqual([s["at"] for s in frame["signals"]], [3, 4, 5])
                for word in ("secret", "worker", "brief.md", "No files changed", tmp):
                    self.assertNotIn(word, json.dumps(frame))
                self.assertFalse(any(s["kind"] == "protected"
                                     for s in cockpit.activity(connection, "secret")["signals"]))

    def test_saved_calls_replay_against_identical_prompts(self):
        rows = drift_probe.replay()
        for arm, hits in (("whole", 6), ("compact", 6), ("recent", 0), ("search", 3)):
            self.assertEqual(rows[arm], dict(hits=hits, false_alarms=0, missed=6 - hits, exact=hits))
        self.assertEqual(rows["silent"], dict(correct=6, regressions=0))
        self.assertEqual(rows["warned"], dict(correct=12, regressions=0))

    def test_missing_source_and_wrong_value_are_withheld(self):
        line = "13 Owner: Production setting invoice.rounding must use half_even."
        for event, value in [(14, "half_even"), (13, "half_up")]:
            self.assertEqual(drift_probe.grounded(line, {"invoice.rounding": dict(event=event, value=value)}), {})
