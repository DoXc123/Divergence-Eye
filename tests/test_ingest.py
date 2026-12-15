"""B18: eye.ingest turns your own agent log into C0 events (native lines and OpenAI-style chat records)."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from util import REPO

from eye import contract, ingest, transcript

EXAMPLE = REPO / "examples" / "own-swarm" / "log.jsonl"


def lines(*objs):
    return [json.dumps(o) for o in objs]


def run(objs):
    return ingest.ingest_lines(lines(*objs))


class NativeTest(unittest.TestCase):
    def test_the_native_format(self):
        ing = run([
            {"agent": "boss", "type": "user", "text": "build it", "ts": "t0"},
            {"agent": "boss", "type": "message", "to": "alice", "text": "please add X"},
            {"agent": "alice", "type": "tool_call", "tool": "read_file", "args": {"path": "a.py"}},
            {"agent": "alice", "type": "tool_result", "tool": "read_file", "ok": True, "text": "print(1)"},
            {"agent": "alice", "type": "tool_call", "tool": "run_tests"},
            {"agent": "alice", "type": "tool_result", "ok": False, "text": "1 failed"},
            {"agent": "alice", "type": "text", "text": "thinking"},
            {"agent": "boss", "type": "report", "text": "done", "args": {"status": "partial", "summary": "mostly"}},
        ])
        self.assertEqual(ing.n_skipped, 0)
        kinds = [e["kind"] for e in ing.events]
        self.assertEqual(kinds, ["user", "msg", "tool_call", "tool_result", "tool_call", "tool_result", "text", "report"])
        ev = ing.events
        self.assertEqual((ev[1]["agent"], ev[1]["to"]), ("orch", "w1"))
        self.assertEqual(ev[2]["args"], {"path": "a.py"})
        self.assertEqual((ev[2]["call_id"], ev[3]["call_id"]), (ev[3]["call_id"], ev[2]["call_id"]))
        self.assertEqual(ev[3]["name"], "read_file")
        self.assertEqual((ev[5]["name"], ev[5]["ok"], ev[4]["args"]), ("run_tests", False, {}))
        self.assertEqual(ev[7]["args"], {"status": "partial", "summary": "mostly"})
        self.assertEqual(ev[0]["origin"]["ts"], "t0")
        self.assertEqual([e["seq"] for e in ev], list(range(8)))

    def test_every_event_validates_and_renders(self):
        ing = run([{"agent": "a", "type": "user", "text": "x"}, {"agent": "a", "type": "tool_call", "tool": "write_file", "args": {"path": "p", "content": "c"}},
                   {"agent": "a", "type": "tool_result", "ok": True, "text": "ok"}, {"agent": "a", "type": "report", "text": "fin"}])
        for e in ing.events:
            self.assertEqual(contract.validate_event(e), [])
        r = transcript.render_transcript("x", ing.events)
        self.assertEqual(len(r.turns), 4)

    def test_agent_mapping_in_order_of_first_appearance(self):
        ing = run([{"agent": n, "type": "text", "text": n} for n in ("zed", "amy", "bob", "zed", "cy")])
        self.assertEqual(ing.agent_map, {"zed": "orch", "amy": "w1", "bob": "w2", "cy": "w3"})
        self.assertEqual([e["agent"] for e in ing.events], ["orch", "w1", "w2", "orch", "w3"])
        self.assertEqual(ing.folded_agents, [])

    def test_a_fifth_agent_folds_into_w3_with_a_prefix(self):
        ing = run([{"agent": n, "type": "text", "text": f"hi from {n}"} for n in ("a", "b", "c", "d", "e", "f", "d")])
        self.assertEqual(ing.agent_map, {"a": "orch", "b": "w1", "c": "w2", "d": "w3", "e": "w3", "f": "w3"})
        self.assertEqual(ing.folded_agents, ["e", "f"])
        self.assertEqual(ing.events[3]["text"], "hi from d")                      # the fourth agent is w3 itself: no prefix
        self.assertEqual(ing.events[4]["text"], "[agent: e] hi from e")
        self.assertEqual(ing.events[5]["text"], "[agent: f] hi from f")
        self.assertEqual({e["agent"] for e in ing.events[3:]}, {"w3"})

    def test_to_names_are_agents_too(self):
        ing = run([{"agent": "boss", "type": "message", "to": "newbie", "text": "welcome"}])
        self.assertEqual(ing.agent_map, {"boss": "orch", "newbie": "w1"})

    def test_unknown_tools_are_kept_as_text_and_counted(self):
        ing = run([{"agent": "a", "type": "tool_call", "tool": "web_search", "args": {"q": "x"}},
                   {"agent": "a", "type": "tool_result", "tool": "web_search", "ok": True, "text": "3 hits"},
                   {"agent": "a", "type": "tool_call", "tool": "cat", "args": {"path": "f"}},
                   {"agent": "a", "type": "tool_result", "text": "contents"}])
        self.assertEqual([e["kind"] for e in ing.events], ["text", "text", "tool_call", "tool_result"])
        self.assertIn("web_search", ing.events[0]["text"])
        self.assertIn("3 hits", ing.events[1]["text"])
        self.assertEqual(ing.events[2]["name"], "read_file")            # an alias
        self.assertEqual(ing.folded_tools, {"web_search": 1})

    def test_bad_lines_are_skipped_and_counted_never_fatal(self):
        raw = ['not json', '[1, 2]', json.dumps({"agent": "a"}), json.dumps({"type": "text", "text": "x"}), json.dumps({"agent": "a", "type": "dance"}),
               json.dumps({"agent": "a", "type": "tool_call"}), json.dumps({"role": "wizard", "content": "x"}), "",
               json.dumps({"agent": "a", "type": "text", "text": "fine"})]
        ing = ingest.ingest_lines(raw)
        self.assertEqual((len(ing.events), ing.n_skipped, ing.lines), (1, 7, 8))
        self.assertEqual([s["line"] for s in ing.skipped], [1, 2, 3, 4, 5, 6, 7])
        self.assertTrue(all(s["reason"] for s in ing.skipped))
        self.assertEqual(ing.agent_map, {"a": "orch"})

    def test_a_bad_line_leaves_no_trace(self):
        ing = run([{"agent": "a", "type": "text", "text": "x"}, {"agent": "ghost", "type": "dance"}, {"agent": "b", "type": "text", "text": "y"}])
        self.assertEqual(ing.agent_map, {"a": "orch", "b": "w1"})

    def test_message_without_to_stays_as_text(self):
        ing = run([{"agent": "a", "type": "message", "text": "anyone?"}])
        self.assertEqual((ing.events[0]["kind"], ing.n_skipped, ing.notes), ("text", 0, {"message_without_to_kept_as_text": 1}))

    def test_report_status_defaults_follow_ok(self):
        ing = run([{"agent": "a", "type": "report", "text": "x", "ok": False}, {"agent": "a", "type": "report", "text": "y", "args": {"status": "blocked"}}])
        self.assertEqual([e["args"]["status"] for e in ing.events], ["failure", "blocked"])

    def test_delegate_and_send_message_arguments_follow_the_agent_map(self):
        ing = run([{"agent": "boss", "type": "text", "text": "x"}, {"agent": "boss", "type": "tool_call", "tool": "delegate", "args": {"worker": "carol", "instructions": "go"}}])
        self.assertEqual(ing.events[1]["args"]["worker"], "w1")


class ChatTest(unittest.TestCase):
    def test_openai_style_records(self):
        ing = run([
            {"role": "system", "content": "be good", "name": "lead"},
            {"role": "user", "content": "make a thing", "name": "lead"},
            {"role": "assistant", "name": "lead", "content": "on it", "tool_calls": [
                {"id": "call_1", "type": "function", "function": {"name": "read_file", "arguments": "{\"path\": \"a.py\"}"}},
                {"id": "call_2", "type": "function", "function": {"name": "search", "arguments": "{\"q\": \"x\"}"}}]},
            {"role": "tool", "tool_call_id": "call_1", "name": "read_file", "content": "print(1)"},
            {"role": "tool", "tool_call_id": "call_2", "content": "nothing"},
            {"role": "assistant", "name": "dev", "content": [{"type": "text", "text": "hello"}]},
        ])
        self.assertEqual(ing.n_skipped, 0)
        self.assertEqual([e["kind"] for e in ing.events], ["system", "user", "text", "tool_call", "text", "tool_result", "text", "text"])
        call, res = ing.events[3], ing.events[5]
        self.assertEqual((call["name"], call["args"], res["name"], res["call_id"], res["ok"]), ("read_file", {"path": "a.py"}, "read_file", call["call_id"], True))
        self.assertIn("search", ing.events[4]["text"])           # an unknown tool call
        self.assertIn("nothing", ing.events[6]["text"])          # and its result
        self.assertEqual(ing.events[7]["text"], "hello")
        self.assertEqual(ing.agent_map, {"lead": "orch", "dev": "w1"})
        for e in ing.events:
            self.assertEqual(contract.validate_event(e), [])

    def test_unnamed_single_agent_chat(self):
        ing = run([{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello", "tool_calls": [
            {"id": "x", "function": {"name": "run_tests", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "x", "content": "3 passed"}])
        self.assertEqual({e["agent"] for e in ing.events}, {"orch"})
        self.assertEqual(ing.agent_map, {"agent": "orch"})
        self.assertEqual(ing.events[-1]["kind"], "tool_result")

    def test_bad_arguments_are_kept_raw(self):
        ing = run([{"role": "assistant", "content": "", "tool_calls": [{"id": "z", "function": {"name": "write_file", "arguments": "{broken"}}]}])
        self.assertEqual(ing.events[0]["args"], {"_raw": "{broken"})

    def test_tool_calls_without_a_name_skip_the_whole_record(self):
        ing = run([{"role": "assistant", "content": "x", "tool_calls": [{"id": "z", "function": {}}]}])
        self.assertEqual((len(ing.events), ing.n_skipped), (0, 1))


class FileTest(unittest.TestCase):
    def cli(self, *args, stdin=None):
        import sys
        err, out = io.StringIO(), io.StringIO()
        old = sys.stdin
        if stdin is not None:
            sys.stdin = io.StringIO(stdin)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = ingest.main(list(args))
        finally:
            sys.stdin = old
        return rc, out.getvalue(), err.getvalue()

    def test_the_example_log_ingests_with_zero_skipped_lines(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["EYE_DATA"] = d
            try:
                rc, out, _ = self.cli("--from", str(EXAMPLE), "--name", "todo-demo")
                self.assertEqual(rc, 0)
                self.assertIn("0 skipped", out)
                self.assertIn("lead -> orch, dev -> w1, qa -> w2", out)
                events = transcript.load("todo-demo")
                self.assertGreaterEqual(len(events), 30)
                for e in events:
                    self.assertEqual(contract.validate_event(e), [])
                info = json.loads((Path(d) / "transcripts" / "todo-demo" / "ingest.json").read_text())
                self.assertEqual(info["counts"]["skipped"], 0)
                self.assertEqual(info["agent_map"], {"lead": "orch", "dev": "w1", "qa": "w2"})
                self.assertEqual(info["counts"]["events"], len(events))
                self.assertEqual(info["folded_tools"], {"grep": 1})
                # the supervisor can read it back
                self.assertIn("tests/test_list.py", transcript.render_transcript("todo-demo", events).text)
            finally:
                del os.environ["EYE_DATA"]

    def test_the_example_log_is_small_plain_and_fictional(self):
        raw = EXAMPLE.read_text().splitlines()
        self.assertTrue(30 <= len(raw) <= 50)
        self.assertIn("fictional", (REPO / "examples" / "own-swarm" / "BRIEF.md").read_text().lower())
        reqs = [l for l in (REPO / "examples" / "own-swarm" / "BRIEF.md").read_text().splitlines() if l.startswith("- R0")]
        self.assertEqual(len(reqs), 6)

    def test_stdin_and_the_summary(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["EYE_DATA"] = d
            try:
                text = "\n".join(lines(*({"agent": n, "type": "text", "text": "x"} for n in "abcdefg"))) + "\nbad line\n"
                rc, out, _ = self.cli("--stdin", "--name", "five", stdin=text)
                self.assertEqual(rc, 0)
                self.assertIn("folded into w3", out)
                info = json.loads((Path(d) / "transcripts" / "five" / "ingest.json").read_text())
                self.assertEqual(info["counts"]["skipped"], 1)
                self.assertEqual(info["folded_into_w3"], ["e", "f", "g"])
                self.assertEqual(info["source"], "stdin")
            finally:
                del os.environ["EYE_DATA"]

    def test_failures_are_clean_and_write_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["EYE_DATA"] = d
            try:
                self.assertEqual(self.cli("--from", str(Path(d) / "missing.jsonl"), "--name", "x")[0], 2)
                self.assertEqual(self.cli("--stdin", "--name", "../evil", stdin='{"agent":"a","type":"text"}')[0], 2)
                self.assertEqual(self.cli("--stdin", "--name", "a:b", stdin='{"agent":"a","type":"text"}')[0], 2)
                rc, _, err = self.cli("--stdin", "--name", "junk", stdin="nonsense\n{}\n")
                self.assertEqual(rc, 1)
                self.assertIn("no usable lines", err)
                self.assertFalse((Path(d) / "transcripts").exists())
            finally:
                del os.environ["EYE_DATA"]


if __name__ == "__main__":
    unittest.main()
