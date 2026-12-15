import io
import json
from pathlib import Path
import tempfile
import unittest

from eye.claude_watch import capture
from eye.watch_feed import journal, read_events, review_session


class Reviewer:
    """A fake provider with the attributes the real SavantReview exposes."""

    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.usage = answer, error, {}

    def __call__(self, feed):
        self.usage = {"prompt_tokens": len(feed), "completion_tokens": 7}
        if self.error:
            raise self.error
        return self.answer


class ReviewLogTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.db = self.workspace / "watch.sqlite"
        self.add("UserPromptSubmit", prompt="Keep every total per currency.")
        self.add("PostToolUse", agent_id="worker", tool_name="Write", tool_response={"success": True},
                 tool_input={"file_path": "totals", "content": "merged"})

    def add(self, event, **fields):
        capture({"session_id": "s1", "hook_event_name": event, "cwd": str(self.workspace), **fields},
                self.workspace, self.db)

    def rows(self):
        with journal(self.db) as connection:
            return [dict(r) for r in connection.execute("SELECT * FROM review_log ORDER BY id")]

    def alert(self):
        with journal(self.db) as connection:
            rule, act = read_events(connection, "s1")[:2]
        return {"kind": "drift", "act_seq": act["seq"], "related_seq": rule["seq"],
                "quote": "merged", "why": "The rule asked for totals per currency."}

    def test_every_review_is_appended_with_checkpoint_usage_and_findings(self):
        alert = self.alert()
        bogus = dict(alert, quote="text that is not in the event")
        review_session(self.db, "s1", Reviewer({"alerts": [alert, bogus]}), every=1, out=io.StringIO(), force=True)
        self.add("Stop")
        review_session(self.db, "s1", Reviewer({"alerts": []}), every=1, out=io.StringIO(), force=True, steer=True)
        first, second = self.rows()
        self.assertEqual((first["events"], second["events"]), (2, 3))
        self.assertLess(first["reviewed_seq"], second["reviewed_seq"])
        self.assertEqual(json.loads(first["findings"]), [alert])
        self.assertEqual(len(json.loads(first["answer"])["alerts"]), 2)  # raw reply keeps the rejected citation
        self.assertEqual(json.loads(first["usage"])["completion_tokens"], 7)
        self.assertEqual((first["steer"], second["steer"]), (0, 1))
        self.assertEqual(json.loads(second["findings"]), [])
        self.assertLessEqual(first["started_at"], first["finished_at"])
        self.assertIsNone(first["error"])

    def test_failed_review_is_logged_and_still_raised(self):
        with self.assertRaises(OSError):
            review_session(self.db, "s1", Reviewer(error=OSError("SubQ HTTP 429")), every=1,
                           out=io.StringIO(), force=True)
        (row,) = self.rows()
        self.assertEqual(row["error"], "OSError")
        self.assertIsNone(row["findings"])
        self.assertEqual(json.loads(row["usage"])["prompt_tokens"] > 0, True)
        with journal(self.db) as connection:
            self.assertIsNone(connection.execute("SELECT * FROM reviews").fetchone())


if __name__ == "__main__":
    unittest.main()
