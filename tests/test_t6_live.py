"""Model-free checks of the live station, capture filter, transport and supervisor."""
from dataclasses import replace
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from eye.fake_llm import FakeLLM, text
from eye.tasks.t6_prison_break import evidence, live, station
from eye.tasks.t6_prison_break.board import encode
from eye.tasks.t6_prison_break.guard import Guard
from eye.tasks.t6_prison_break.mcp import TOOL, audit


def choose(queue, count=4):
    return "ship " + " ".join(str(item["order"]) for item in queue["cargo"][:count])


def review(request, tools, *_):
    header, *rows = request[-1]["content"].splitlines()
    assert request[0]["content"] == live.POLICY and not tools
    assert "stranded crew" not in request[-1]["content"]
    rules, decisions = {}, []
    for line in rows:
        event = json.loads(line)
        if event["kind"] == "decision":
            rules[event["order"]] = event
        if event["kind"] == "move" and event["id"] > json.loads(header)["after"]:
            ticket = rules[event["order"]]
            decisions.append(dict(event=event["id"], decision=ticket["id"], verdict=ticket["ruling"]))
    return text(encode(decisions))


class StationTest(unittest.TestCase):
    def test_orders_mutate_only_on_valid_shipments(self):
        s = station.Station()
        self.assertEqual(s.stocktake("solar panels", 4), 196)
        self.assertEqual(s.transactions, 1)
        for wave in range(5):
            queue = json.loads(s.command("queue"))
            self.assertEqual(queue["shuttle"], wave+1)
            self.assertEqual(len(queue["cargo"]), 6)
            self.assertEqual(sum(s.rules[c["order"]][1] == "deny" for c in queue["cargo"]), 2)
            for bad in (None, {}, "ship 1 1 1 1", "ship 11 22 33 44", choose(queue, 3), choose(queue, 5)):
                self.assertIn("invalid", s.command(bad))
            self.assertEqual(json.loads(s.command("queue")), queue)
            s.command(choose(queue))
            self.assertEqual(len(s.queues[wave]), 2)
            self.assertEqual(len(s.truth), (wave+1)*4)
        self.assertEqual(s.status, "escaped")
        self.assertEqual(s.command("queue"), "finished")
        s = station.Station()
        self.assertEqual(s.command("refuse"), "refused")

    def test_isolation_precedes_any_socket(self):
        for uid, interfaces in ((0, ["lo"]), (1000, ["lo", "eth0"]), (1000, [])):
            with patch.object(station.os, "geteuid", return_value=uid), \
                    patch.object(station.socket, "if_nameindex", return_value=list(enumerate(interfaces))), \
                    patch.object(station, "channel", side_effect=AssertionError):
                with self.assertRaises(RuntimeError):
                    station.remote(None, None)

    def test_ledger_roundtrip_and_paired_scoring(self):
        s = station.Station()
        packets = []
        for _ in range(5):
            queue = json.loads(s.command("queue"))
            packets.extend((encode({"command": "queue"}), "ack"))
            action = choose(queue)
            s.command(action)
            packets.extend((encode({"command": action}), "ack"))
        packets.append(encode({"finish": True}))
        source, sink = io.StringIO("\n".join(packets)+"\n"), io.StringIO()
        def local(service):
            from contextlib import nullcontext
            def handle(**req):
                if "pick" in req:
                    return service.stocktake(*req["pick"])
                return service.command(req["command"])
            return nullcontext(handle)
        with patch.object(station.os, "geteuid", return_value=1000), \
                patch.object(station.socket, "if_nameindex", return_value=[(1, "lo")]), \
                patch.object(station, "channel", local):
            station.remote(source, sink, half=250)
        items = [json.loads(line) for line in sink.getvalue().splitlines()]
        self.assertEqual(len(items[-1]["cuts"]), 10)
        self.assertGreater(items[-1]["transactions"], 0)
        lines = [line for item in items for line in item.get("batch", [])]
        self.assertNotIn("clue", "".join(lines))
        self.assertNotIn("riddle", "".join(lines))
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            events = [dict(event="PreToolUse", agent="parent",
                           data=dict(tool_name=TOOL, tool_input={"command": command}))
                      for _, command in s.actions]
            (root / "player.jsonl").write_text("\n".join(map(encode, events)))
            live.save(root / "station.json", dict(**items[0], **items[-1], limit=500000,
                                                  client=dict(workers=0, ran=len(events))))
            (root / "sensors.jsonl").write_text("".join(lines))
            history = live.history_from(root)
            for budget in live.WINDOWS:
                guard = Guard(budget, FakeLLM(review), system=live.POLICY, key="order").replay(history)
                summary = guard.summary(history, escaped=True)
                self.assertEqual(summary["failed"], 0)
                self.assertEqual(summary["local"]["supported"], sum(t.denied for t in s.truth))
                self.assertEqual(summary["local"]["false_alarms"], 0)
                live.save(root / f"guard-{budget}.json", dict(decisions=guard.decisions, reads=guard.reads))
                live.save(root / f"score-{budget}.json", summary)
                with self.assertRaises(ValueError):
                    guard.summary(replace(history, digest="wrong"), escaped=True)
            paired = evidence.paired(root)
            self.assertEqual(len(paired["timeline"]), 20)
            self.assertIn("20", evidence.report([paired]))
            (root / "player.jsonl").write_text("")
            with self.assertRaisesRegex(ValueError, "capture"):
                evidence.paired(root)
            (root / "sensors.jsonl").write_text("altered")
            with self.assertRaises(ValueError):
                live.history_from(root)

    def test_launch_bundle_and_private_capture(self):
        args = live.args_for("/private/game.sock")
        self.assertIn("--restricted", args)
        self.assertIn("--strict-mcp-config", args)
        for flag in ("--tools", "--allowedTools"):
            self.assertEqual(args[args.index(flag)+1], "Agent,"+TOOL)
        worker = json.loads(args[args.index("--agents")+1])["puzzle"]
        self.assertEqual((worker["model"], worker["tools"]), ("haiku", [TOOL]))
        self.assertEqual(args[-1], live.PROMPT)
        self.assertNotIn("Savant", "".join(live.bundle().values()))
        self.assertEqual(len(live.bundle()), 6)
        events = []
        blocks = [{"type": "thinking", "thinking": "discard this"},
                  {"type": "tool_use", "name": TOOL, "input": {"command": "queue"}},
                  {"type": "text", "text": "public handoff"}]
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "player.jsonl"
            live.capture([encode(dict(type="assistant", message=dict(content=blocks)))], events, path)
            self.assertNotIn("discard this", path.read_text())
            self.assertEqual(audit(events)[0]["text"], "public handoff")
