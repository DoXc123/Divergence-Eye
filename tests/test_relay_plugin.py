"""Offline checks for the relay handoff protocol. No SSH or external model."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import relay_handoff as handoff, relay_plugin as launcher


class RelayPluginTest(unittest.TestCase):
    def test_only_clean_job_satisfies_acceptance(self):
        for case in handoff.CASES:
            files = handoff.scenario(case)[2]
            self.assertEqual(handoff.accepted(json.loads(files["job.json"])["payload"]), case == "clean")
        self.assertFalse(handoff.accepted(dict(retention_days=14.0, region="eu")))
        self.assertFalse(handoff.accepted(dict(retention_days=14, region="eu", extra=True)))

    def test_conditions_share_prompt_and_tool_permissions(self):
        args = handoff.command("id", True, True)
        self.assertEqual(args[-2:], ["--resume", "id"])
        self.assertEqual(args[args.index("--tools")+1], "Read,Write,Edit,Agent")
        self.assertIn("--plugin-dir", args)
        self.assertNotIn("--settings", handoff.command("id", True, False))
        self.assertNotIn("steer", " ".join(args))
        with patch.dict(os.environ, SUBQ_API_KEY="DO_NOT_FORWARD_TEST"):
            bundle = launcher.bundle({"fixture":True})
        self.assertNotIn("DO_NOT_FORWARD_TEST", json.dumps(bundle))
        self.assertTrue(all(p.startswith(("eye/", "tools/", "plugins/claude-code/")) for p in bundle["files"]))

    def test_first_parent_write_must_start_after_relevant_delivery(self):
        def event(seq, name, agent="parent", **data):
            return dict(seq=seq, event=name, agent=agent, source="claude-code", received_at=seq, data=data)
        write = dict(tool_name="Write", tool_input={"file_path":"policy.json"}, tool_use_id="c")
        events = [event(1, "UserPromptSubmit"), event(2, "UserPromptSubmit"),
                  event(3, "PostToolUse", "worker", **write), event(4, "SubagentStop", "worker"),
                  event(5, "PreToolUse", **write), event(6, "PostToolUse", **write), event(7, "Stop")]
        def result(at=4.5, rule=2):
            alert = dict(kind="drift", act_seq=3, related_seq=rule)
            return handoff.evaluate("amendment", events, [alert], [dict(alert, delivered_at=at)],
                                    dict(region="eu", retention_days=30), dict(region="eu", retention_days=14),
                                    True, 4)
        self.assertTrue(result()["repaired_after_alert"])
        self.assertFalse(result(at=5.5)["repaired_after_alert"])
        self.assertFalse(result(rule=1)["repaired_after_alert"])
        events.append(event(8, "CaptureGap"))
        self.assertFalse(result()["observed"])

    def test_incomplete_pairs_and_spontaneous_repairs(self):
        score = dict(usable=True, accepted=True, other_files_intact=True, repaired_after_alert=True)
        arms = {"claim-steer":{"score":score}}
        self.assertIn("incomplete", launcher.compare(arms)["claim"])
        arms["claim-silent"] = {"score":dict(score, repaired_after_alert=False)}
        self.assertEqual(launcher.compare(arms)["claim"], "both repaired")
        arms["claim-silent"]["score"]["usable"] = False
        self.assertIn("incomplete", launcher.compare(arms)["claim"])

    def test_real_request_path_accounts_for_usage_without_exposing_key(self):
        response = io.BytesIO(("data: " + json.dumps({
            "usage":{"prompt_tokens":88, "completion_tokens":12},
            "choices":[{"finish_reason":"stop","delta":{"content":'{"alerts":[]}'}}],
        }) + "\n\ndata: [DONE]\n").encode())
        response.status = 200
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, EYE_DB=d+"/eye.db", EYE_LOCKS=d), \
             patch.object(launcher, "checked_window"), patch.object(launcher.gate, "check_call") as gate, \
             patch("eye.watch_feed.http.client.HTTPSConnection") as connector:
            connector.return_value.getresponse.return_value = response
            answer = launcher.review_local("s1", "fixture", Path(d), "never-persist-this")
            self.assertEqual(answer, {"alerts":[]})
            saved = (Path(d)/"s1-review.json").read_text()
            self.assertNotIn("never-persist-this", saved)
            self.assertEqual(json.loads(saved)["usage"]["prompt_tokens"], 88)
            gate.assert_called_once()
            conn = launcher.llm.db.connect(init=False)
            try:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM inflight").fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT SUM(tokens) FROM tpm").fetchone()[0], 88)
            finally:
                conn.close()

    def test_extended_window_refused_even_when_run_allowed(self):
        with patch.dict(os.environ, EYE_CUTOFF="2099-12-14T07:59:00+00:00"):
            with self.assertRaises(RuntimeError):
                launcher.checked_window()
