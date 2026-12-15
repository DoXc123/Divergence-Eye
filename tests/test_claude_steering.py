import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from eye.claude_watch import capture
from eye.watch_feed import journal, read_events, review_session


HOOK = Path(__file__).resolve().parents[1] / "plugins" / "claude-code" / "capture.py"


class ClaudeSteeringTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.db = self.workspace / "watch.sqlite"
        capture(self.payload("UserPromptSubmit", prompt="Use the amended orange label."), self.workspace, self.db)
        (self.workspace / "label").write_text("blue")
        self.registry = self.workspace / "registry.json"
        entry = dict(id="REQ-1", seq=10, rule="label", scope=["label"], kind="requirement",
                     text="Use the amended orange label.", source="event:1", authority="human", supersedes=[])
        self.registry.write_text(json.dumps(dict(project="handoff-demo", entries=[entry])))
        capture(self.payload("PostToolUse", agent_id="worker", tool_name="Write",
                             tool_input=dict(file_path="label", content="blue"), tool_response={"success": True}),
                self.workspace, self.db)

    def payload(self, event, **fields):
        return {"session_id": "handoff-demo", "hook_event_name": event, "cwd": str(self.workspace), **fields}

    def review(self, steer):
        with journal(self.db) as connection:
            target, act = read_events(connection, "handoff-demo")[:2]
        alert = {"kind": "drift", "act_seq": act["seq"], "related_seq": target["seq"],
                 "quote": "blue", "why": "The handoff used the superseded label."}
        review_session(self.db, "handoff-demo", lambda _: {"alerts": [alert]}, every=1,
                       out=io.StringIO(), force=True, steer=steer, approval=self.registry, workspace=self.workspace)

    def hook(self, event="PostToolUse", *, enabled=True, **fields):
        env = os.environ | {"DIVERGENCE_EYE_WORKSPACE": str(self.workspace), "DIVERGENCE_EYE_STATE": str(self.db),
                            "DIVERGENCE_EYE_STEER": "1" if enabled else "0"}
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(self.payload(event, **fields)),
                                text=True, capture_output=True, check=True, env=env)
        return json.loads(result.stdout) if result.stdout else None

    def test_parent_receives_validated_finding_once(self):
        self.review(steer=True)
        self.assertIsNone(self.hook(agent_id="worker"))
        output = self.hook()
        self.assertEqual(output["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        message = output["hookSpecificOutput"]["additionalContext"]
        self.assertIn("blue", message)
        self.assertIn("Use the amended orange label", message)
        self.assertIsNone(self.hook())
        with journal(self.db) as connection:
            self.assertEqual(connection.execute("SELECT hook FROM steering_deliveries").fetchone()[0], "PostToolUse")

    def test_continue_once_at_stop(self):
        self.review(steer=True)
        self.assertIsNone(self.hook("Stop", stop_hook_active=True))
        self.assertEqual(self.hook("Stop", stop_hook_active=False)["decision"], "block")
        self.assertIsNone(self.hook("Stop"))

    def test_new_user_prompt_supersedes_pending_feedback(self):
        self.review(steer=True)
        self.hook("UserPromptSubmit", prompt="The blue label is approved now.")
        self.assertIsNone(self.hook())

    def test_steering_requires_opt_in_on_both_sides(self):
        self.review(steer=False)
        self.assertIsNone(self.hook())
        self.hook("PostToolUse", tool_use_id="new-event")
        self.review(steer=True)
        self.assertIsNone(self.hook(enabled=False))
        self.assertIsNotNone(self.hook())
