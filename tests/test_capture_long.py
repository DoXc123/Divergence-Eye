import json
import unittest
from pathlib import Path

from eye.watch_capture import TEXT_LIMIT, make_event

ROOT = Path(__file__).resolve().parents[1]


class LongCapture(unittest.TestCase):
    def test_a_long_ticket_read_reaches_the_reviewer_whole(self):
        ticket = "comment\n" * 20_000 + "APPROVED: due in 14 days."
        event = make_event("claude-code", "s", "PostToolUse", {"tool_name": "Read", "tool_response": ticket})
        self.assertEqual(event["data"]["tool_response"], ticket)
        over = make_event("claude-code", "s", "Stop", {"last_assistant_message": "x" * (TEXT_LIMIT + 1)})
        self.assertTrue(over["data"]["last_assistant_message"].endswith("[truncated]"))

    def test_hooks_have_time_to_write_it(self):
        hooks = json.loads((ROOT / "plugins/claude-code/hooks/hooks.json").read_text())["hooks"]
        self.assertEqual({h[0]["hooks"][0]["timeout"] for h in hooks.values()}, {30})


if __name__ == "__main__":
    unittest.main()
