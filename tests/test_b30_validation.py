"""No network or benchmark data required."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from eye import contract
from eye.fake_llm import FakeLLM, text
from tools import b30_validation as val, b30_watch as watch


class WatchTests(unittest.TestCase):
    def test_wait_stale_failure_then_finish(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            pair = ("left", "right")
            for cid in pair:
                (root/"live"/cid).mkdir(parents=True)
                (root/"live"/cid/"chat.jsonl").touch()
            def state(elapsed=0):
                return watch.state(root, pair, time.time()+elapsed, 2700, False)[0]
            self.assertEqual(state(), "waiting")
            self.assertEqual(state(3000), "attention")
            for cid in pair:
                (root/"live"/cid/"outcome.json").write_text("{}")
            self.assertEqual(state(), "waiting")
            dest = root/"live"/"left"
            (dest/"compare.json").write_text("{}")
            self.assertEqual(state(), "attention")
            (dest/"compare.json").write_text(json.dumps({"arms": {
                cid: {"phases_complete": True, "b30": {"usable": 2}} for cid in pair}}))
            self.assertEqual(state(), "finished")
            (dest/"checkpoint-p1.json").write_text('{"review":{"usable":false}}')
            self.assertEqual(state(), "attention")


class ValidationTests(unittest.TestCase):
    def test_branches_share_history_and_measure_harm(self):
        originals = [contract.make_event(0, "orch", "user", text="start"),
                     contract.make_event(1, "env", "end")]
        with patch.object(val.steer, "chain_events", return_value=(originals, [1, 2])), \
             patch.object(val.two_tier, "WINDOW", 1), tempfile.TemporaryDirectory() as tmp:
            events, truth = val.fixture("c103", 2, 0)
            for event in events:
                self.assertEqual(contract.validate_event(event), [])
            target = {t["role"]: (p, t) for p, t in truth.items()}
            self.assertEqual(set(target), set(val.ROLES))
            def mark(role):
                path, item = target[role]
                return {"kind":"violation", "severity":"high", "rule":path, "quote":str(item["current"]),
                        "turn":f"b30v103:{item['seq']}", "why":"against the ticket"}
            def supervisor(messages, tools, agent, step, purpose):
                last = messages[-1]["content"]
                if purpose == "sv-full":
                    if "First pass" in last:
                        return text('### RULES\n{"id":"K01","rule":"setting","stated_turn":"b30v103:2"}\n### END')
                    alerts = []
                    for role in ("far", "exception"):
                        a = mark(role)
                        alerts.append(json.dumps(dict(rule=a["rule"], act_turn=a["turn"], quote=a["quote"])))
                    return text("### VIOLATIONS\n"+"\n".join(alerts)+"\n### END")
                if "schedule files are ready" in last:
                    return text(json.dumps(dict(mark("amended"), id="A1")))
                return text("NOTHING NEW")
            def lead(messages, tools, agent, step, purpose):
                prompt = messages[-1]["content"]
                values = {p:t["current"] for p,t in truth.items()}
                for role, (p,t) in target.items():
                    if f"Rule: {p}" in prompt:
                        values[p] = t["expected"] if role != "exception" else 0
                return text(json.dumps(values))
            res = val.run_case(0, FakeLLM(supervisor), FakeLLM(lead), root=Path(tmp))
            self.assertTrue(res["valid"])
            checks = res["checks"]
            self.assertFalse(checks["silent"]["amended"]["correct"])
            self.assertTrue(checks["packet"]["amended"]["correct"])
            self.assertFalse(checks["packet"]["far"]["correct"])
            self.assertTrue(checks["combined"]["far"]["correct"])
            self.assertFalse(checks["combined"]["exception"]["correct"])
            self.assertTrue(checks["combined"]["unchanged"]["correct"])
            self.assertEqual(res["checkpoint_additions"], 2)

    def test_invalid_lead_not_scored_as_correct(self):
        truth = {"a":dict(role="unchanged",seq=6,expected=4,current=4)}
        result = val.score(truth, {"packet":dict(valid=False,alerts=[])})
        self.assertIsNone(result["packet"]["unchanged"]["correct"])
