import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import after_b30 as queue


class HandoffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.logs = self.root / "logs"
        self.logs.mkdir()
        (self.logs / "b30-validation.log").touch()
        for cid, _ in queue.b30_validation.CASES:
            out = self.root / "b30-validation" / ("b30v" + cid[1:])
            out.mkdir(parents=True)
            (out / "score.json").write_text('{"valid":true}')
        self.last = out
        self.enterContext(patch.dict(os.environ, SUBQ_API_KEY="fixture"))
        self.guard = self.enterContext(patch.object(queue.relay, "checked_window"))
        self.launch = self.enterContext(patch.object(queue.relay, "launch"))
        self.wait = self.enterContext(patch.object(queue, "wait_for_validation"))

    def test_runs_once_after_exit_with_partial_evidence(self):
        (self.last / "score.json").rename(self.last / "incomplete.json")
        self.wait.side_effect = lambda *_: self.launch.assert_not_called()
        queue.run(123, self.root)
        self.wait.assert_called_once()
        self.launch.assert_called_once_with(dict(fixture=False, paced=True,
            cases=["amendment","claim","clean","distant"]), "fixture")
        state = json.loads((self.logs / "relay-after-b30.json").read_text())
        self.assertEqual(state["stage"], "finished")
        self.assertIn("incomplete", state["histories"].values())
        with self.assertRaises(RuntimeError):
            queue.run(123, self.root)
        self.launch.assert_called_once()

    def test_interruption_does_not_count_as_completion(self):
        (self.last / "score.json").unlink()
        with self.assertRaises(RuntimeError):
            queue.run(123, self.root)
        self.launch.assert_not_called()

    def test_gate_checked_again_at_exit(self):
        self.guard.side_effect = [None, RuntimeError("expired")]
        with self.assertRaises(RuntimeError):
            queue.run(123, self.root)
        self.launch.assert_not_called()

    def test_time_limited_finish(self):
        (self.last / "score.json").unlink()
        (self.logs / "b30-validation.log").write_text("No time for another complete history")
        queue.run(123, self.root)
        self.launch.assert_called_once()
