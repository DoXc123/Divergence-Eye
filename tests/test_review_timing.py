import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from eye.watch_feed import journal
from tools.review_timing import report


class TimingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "journal.sqlite"
        with journal(self.db) as db:
            for i, session in enumerate(["private", "private", "another"], 1):
                db.execute("INSERT INTO events VALUES (?,?,NULL,?)",
                           (i, session, json.dumps(dict(received_at=i, text="private"))))

    def test_findings_repeated_between_reviews_and_missing_usage(self):
        findings = json.dumps([dict(kind="drift", act_seq=2, related_seq=1, quote="private")])
        usage = json.dumps(dict(prompt_tokens=1000, completion_tokens=100))
        with journal(self.db) as db:
            db.executemany("INSERT INTO review_log VALUES(NULL,?,2,2,?,?,?,?,NULL,?,?)", [
                ("private", 3, 5, 0, usage, findings, None),
                ("private", 5, 8, 1, None, findings, None),
                ("private", 9, 10, 1, None, None, "failure"),
                ("another", 10, 50, 0, usage, findings, None)])
            db.execute("INSERT INTO steering_deliveries VALUES ('private','drift',2,1,'Stop',9)")
        data = report(self.db, "private")
        self.assertNotIn("private", json.dumps(data))
        self.assertEqual((data["attempts"], data["failed"], data["attempts_with_usage"]), (3, 1, 1))
        self.assertEqual(data["estimated_usd_for_known_usage"], .00015)
        self.assertEqual(data["request_duration"]["median_s"], 2)
        self.assertEqual(data["unique_findings"], 1)
        self.assertEqual(data["act_to_first_finding"]["median_s"], 3)
        self.assertEqual(data["steering_findings_with_hook"], 1)
        self.assertEqual(data["act_to_hook"]["median_s"], 7)

    def test_old_journal_is_left_unchanged(self):
        with journal(self.db) as db:
            db.execute("DROP TABLE review_log")
        before = self.db.read_bytes()
        with self.assertRaisesRegex(ValueError, "predates review logging"):
            report(self.db, "private")
        self.assertEqual(self.db.read_bytes(), before)

    def test_absence_is_not_zero_latency_or_zero_cost(self):
        data = report(self.db, "private")
        self.assertIsNone(data["act_to_hook"]["median_s"])
        self.assertIsNone(data["estimated_usd_for_known_usage"])
        with self.assertRaises(ValueError):
            report(self.db, "other")
        missing = self.db.with_name("absent")
        with self.assertRaises(sqlite3.OperationalError):
            report(missing, "other")
        self.assertFalse(missing.exists())
