import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from tools import natural_context as natural
from eye import watch_feed


class NaturalContextTest(unittest.TestCase):
    def test_relative_paths_stay_inside_the_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertEqual(natural.relative(root, str(root / "app/main.py")), "app/main.py")
            self.assertEqual(natural.relative(root, "app/main.py"), "app/main.py")
            self.assertEqual(natural.relative(root, "/elsewhere/secret.txt"), "")

    def test_no_share_scope_means_no_history_is_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".eye").mkdir()
            with sqlite3.connect(root / ".eye/watch.sqlite") as db:
                db.executescript(watch_feed.SCHEMA)
                db.execute("INSERT INTO events(session, source_id, payload) VALUES ('s','1',?)",
                           (json.dumps(dict(event="PostToolUse", agent="w1", session="s",
                                           data=dict(tool_input=dict(file_path="app/main.py")))),))
            self.assertEqual(natural.allowed(root), [])
            self.assertEqual(natural.history(root), [])

    def test_register_has_no_events_and_open_keeps_all(self):
        rows = [dict(seq=index, event="PostToolUse", data=dict(tool_input=dict(file_path=f"app/{index}.py")))
                for index in range(1, 21)]
        self.assertEqual(natural.rows_for(rows, "register"), [])
        self.assertEqual(natural.rows_for(rows, "open"), rows)
        self.assertLessEqual(len(natural.rows_for(rows, "cap-200k")), len(rows))


if __name__ == "__main__":
    unittest.main()
