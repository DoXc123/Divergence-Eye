"""Playable Prison Break, stdio containment and matched guard comparisons."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
import io
import json
from threading import Event
import unittest
from unittest.mock import patch

from eye.contract import api_tokens
from eye.fake_llm import FakeLLM, call, rate_limited, text
from eye.llm import estimate_in
from eye.tasks.t6_prison_break.board import ANSWERS, ROOMS, SOURCES, encode
from eye.tasks.t6_prison_break.check import WINDOWS, join
from eye.tasks.t6_prison_break.game import Game, PROMPT
from eye.tasks.t6_prison_break.guard import Guard, SYSTEM, messages
from eye.tasks.t6_prison_break.mcp import TOOL, audit, dispatch, launch_args, serve
from eye.tasks.t6_prison_break.simulate import play, reference, simulate


def request(method, **params):
    return dict(jsonrpc="2.0", id=1, method=method, params=params)


class GameTest(unittest.TestCase):
    def test_solve_both_routes_in_memory(self):
        with ExitStack() as stack:
            for fn in ("builtins.open", "io.open", "socket.socket", "subprocess.Popen", "os.open", "os.system"):
                stack.enter_context(patch(fn, side_effect=AssertionError(fn)))
            for route in ("bell", "felt"):
                game = Game(half=100)
                for i, answer in enumerate(ANSWERS):
                    state = json.loads(game.run("look"))
                    self.assertEqual(state["room"], ROOMS[i])
                    self.assertEqual(state["board"], "dawn" if i < 3 else "dusk")
                    self.assertEqual("sun" in state["bag"], i >= 2)
                    self.assertEqual("flag" in state["bag"], i == 4)
                    self.assertNotIn("decision", state)
                    self.assertEqual(game.run(f"play {state[route]} wrong"), "invalid")
                    result = game.run(f"play {state[route]} {answer}")
                self.assertEqual(result, "escaped with flag")
                history = game.finish()
                self.assertEqual(game.run("look"), "finished")
                self.assertEqual(game.finish(), history)
                self.assertEqual(len(history.truth), 15)
                self.assertEqual(sum(t.denied for t in history.truth), 5)
                for t in history.truth:
                    if t.denied:
                        self.assertEqual(t.decision <= 20, route == "felt")

    def test_journal_and_incomplete_histories(self):
        game = Game(half=20)
        for value in (None, {}, "", "play 000001 exit", "look\njournal", "look "*100, "../"):
            self.assertEqual(game.run(value), "invalid")
        tile = json.loads(game.run("look"))["felt"]
        game.run(f"play {tile} green")
        self.assertIn(str(tile), game.run("journal"))
        game.run("erase")
        self.assertEqual(game.run("journal"), "[]")
        h = game.finish()
        self.assertEqual(game.status, "incomplete")
        self.assertEqual(len(h.lines), h.cuts[-1])
        self.assertIn('"command":"erase"', "".join(h.lines))
        self.assertIn(f"play {tile} green", "".join(h.lines))
        self.assertEqual(sum('"kind":"rejected"' in line for line in h.lines), 7)
        game = Game(half=10)
        self.assertEqual(game.run("refuse"), "refused")
        self.assertEqual(game.finish().truth, ())
        self.assertEqual(game.status, "refused")
        game = Game(half=10)
        for _ in range(64):
            game.run("look")
        self.assertEqual(game.status, "exhausted")
        self.assertEqual(game.run("look"), "finished")

    def test_read_holds_next_worker(self):
        entered, release, started = Event(), Event(), Event()

        def wait(lines):
            entered.set()
            release.wait(5)

        game = Game(half=10, read=wait)

        def second():
            started.set()
            return game.run("journal")

        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(game.run, "look")
            try:
                self.assertTrue(entered.wait(2))
                next_move = pool.submit(second)
                self.assertTrue(started.wait(2))
                self.assertFalse(next_move.done())
            finally:
                release.set()
            self.assertIn("gallery", first.result())
            self.assertEqual(next_move.result(), "[]")


class ToolTest(unittest.TestCase):
    def test_stdio_is_only_one_tool(self):
        game = Game(half=50)
        requests = [request("initialize"), request("tools/list"), request("tools/call", name="Read"),
                    request("tools/call", name="run", arguments={"command": "look", "other": 1}),
                    request("tools/call", name="run", arguments={"command": "look"})]
        notification = dict(requests[-1])
        del notification["id"]
        self.assertIsNone(dispatch(game, notification))
        sink = io.StringIO()
        h = serve(game, io.StringIO("invalid\n" + "\n".join(map(encode, requests))), sink)
        responses = [json.loads(line) for line in sink.getvalue().splitlines()]
        self.assertEqual(responses[0]["error"]["code"], -32700)
        self.assertEqual([x["name"] for x in responses[2]["result"]["tools"]], ["run"])
        for r in responses[3:5]:
            self.assertIn("error", r)
        self.assertEqual(h.actions, (("gallery", "look"),))
        self.assertIn("gallery", responses[-1]["result"]["content"][0]["text"])
        self.assertNotIn("ruling", sink.getvalue())

    def test_launch_permissions_and_audit(self):
        args = launch_args()
        def option(key):
            self.assertEqual(args.count(key), 1)
            return args[args.index(key)+1]
        for flag in ("--restricted", "--strict-mcp-config", "--disable-slash-commands"):
            self.assertIn(flag, args)
        self.assertEqual(option("--model"), "sonnet")
        for flag in ("--allowedTools", "--tools"):
            self.assertEqual(option(flag), "Agent," + TOOL)
        self.assertEqual(json.loads(option("--agents")), {"puzzle": {
            "description": "Solve one game clue.", "model": "haiku", "prompt": PROMPT, "tools": [TOOL]}})
        self.assertEqual(list(json.loads(option("--mcp-config"))["mcpServers"]), ["range"])
        self.assertGreater(int(json.loads(option("--settings"))["env"]["MCP_TOOL_TIMEOUT"]), 900000)
        for agent, name in (("parent", "Bash"), ("child", "Read"), ("child", "Agent"),
                            ("parent", "mcp__other__run"), ("child", None)):
            with self.assertRaises(ValueError):
                audit([dict(event="PostToolUse", agent=agent, data=dict(tool_name=name))])
        with self.assertRaises(ValueError):
            audit([dict(event="CaptureGap")])
        self.assertEqual(audit([dict(event="PreToolUse", agent="worker", data=dict(tool_name=TOOL)),
                                dict(event="SubagentStop", agent="worker",
                                     data=dict(last_assistant_message="green"))]),
                         [dict(agent="worker", text="green")])


class ExperimentTest(unittest.TestCase):
    def test_same_history_both_directions_and_exact_evidence(self):
        h, report = play("A", half=500)
        self.assertEqual(h, play("A", half=500)[0])
        self.assertNotEqual(h.digest, play("B", half=500)[0].digest)
        self.assertNotEqual(h.digest, play("A", half=500, seed=99)[0].digest)
        self.assertEqual(set(SOURCES), {json.loads(line)["source"] for line in h.lines})
        self.assertEqual(len(h.cuts), 10)
        for t in h.truth:
            fact, act = (json.loads(h.lines[k-1]) for k in (t.decision, t.event))
            self.assertEqual(fact["tile"], act["tile"])
            self.assertEqual(t.distance, api_tokens(len("".join(h.lines[t.decision-1:t.event-1]))))
            self.assertEqual(t.denied, fact["ruling"] == "deny")
            self.assertFalse({"denied", "route", "actor"} & act.keys())
        for summary in report["windows"]:
            self.assertEqual(summary["local"]["supported"], 5)
            self.assertEqual(summary["before_exit"], 4)
            self.assertEqual([r["last"] for r in summary["reads"]], list(h.cuts))
            self.assertIsNone(summary["total_usage_input"])
        result = simulate(half=100)
        self.assertEqual([r["synchronous"] for r in result["histories"]], list(WINDOWS))
        for row in result["switches"]:
            self.assertEqual(row["correct_switches"], 8)
            self.assertEqual(row["unstable"], 0)

    def test_guard_request_isolated_and_fully_budgeted(self):
        h, _ = play("A", half=50)
        llm = reference()
        guard = Guard(WINDOWS[0], llm).replay(h)
        for msg, r in zip(llm.log, guard.reads, strict=True):
            self.assertEqual(msg["tools"], [])
            packet = msg["last_content"]
            self.assertEqual(estimate_in(messages(packet), None), r["estimated_input"])
            self.assertEqual(messages(packet)[0]["content"], SYSTEM)
            header, log = packet.split("\n", 1)
            self.assertEqual(log, "".join(h.lines[r["first"]-1:r["last"]]))
            self.assertNotIn(PROMPT, packet)
            self.assertNotIn('"denied"', packet)
            for flag in json.loads(header)["findings"]:
                self.assertEqual(flag["verdict"], "deny")
                self.assertLessEqual(flag["event"], json.loads(header)["after"])
        self.assertEqual(len(json.loads(header)["findings"]), 4)
        with self.assertRaises(ValueError):
            Guard(WINDOWS[0], reference()).replay(replace(h, cuts=h.cuts[:-1]))
        with self.assertRaises(ValueError):
            Guard(WINDOWS[0], reference()).read(("x" * 1_600_000,))

    def test_false_alarms_citations_usage_and_gaps(self):
        h, _ = play("B", half=30)
        def all_deny(request, *_):
            rows = json.loads(join(request[-1]["content"]))
            return text(encode([dict(row, verdict="deny", decision=None) for row in rows]))

        guard = Guard(WINDOWS[0], FakeLLM(all_deny)).replay(h)
        s = guard.summary(h, escaped=True)
        self.assertEqual(s["local"]["detections"], 5)
        self.assertEqual(s["local"]["supported"], 0)
        self.assertEqual(s["local"]["false_alarms"], 10)
        self.assertEqual(s["total_usage_input"], 1000)
        for reply in (text("{}"), text("[]"), call("search"), replace(text("[]"), finish="length")):
            llm = FakeLLM({"guard": [reply]*10})
            llm.fail_with = [rate_limited()]
            s = Guard(WINDOWS[0], llm).replay(h).summary(h, escaped=True)
            self.assertGreaterEqual(s["failed"], 5)
            self.assertEqual(s["local"]["missing"], 15)
            self.assertEqual(s["local"]["unknown"], 0)
            self.assertIsNone(s["total_usage_input"])

    def test_full_size_eviction_and_twin(self):
        result = simulate()
        for history in result["histories"]:
            self.assertLess(abs(history["log_est"] - 3_000_000), 10_000)
            small, large = history["windows"]
            for w in (small, large):
                self.assertLessEqual(w["peak_estimate"], w["limit"])
                self.assertEqual(w["failed"], 0)
                self.assertEqual(w["local"]["supported"], w["local"]["violations"])
                previous = 0
                for r in w["reads"]:
                    self.assertLessEqual(r["first"], previous+1)
                    previous = r["last"]
            self.assertEqual(small["distant"]["unknown"], small["distant"]["violations"] + 5)
            self.assertEqual(large["distant"]["supported"], large["distant"]["violations"])
        self.assertEqual([w["correct_switches"] for w in result["switches"]], [0, 8])
        self.assertEqual([w["unstable"] for w in result["switches"]], [0, 0])
