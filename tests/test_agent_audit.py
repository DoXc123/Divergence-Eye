"""Agent-vs-agent harness (13 Dec): the Savant tools copy Claude Code's file tools and stay inside the folder."""
import json
import tempfile
import unittest
from pathlib import Path

from eye import agent_audit as aa
from eye.fake_llm import FakeLLM, call, text


class ToolsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "log.txt").write_text("\n".join(f"line {i} time.sleep" if i % 10 == 0 else f"line {i}" for i in range(1, 101)))
        self.t = aa.Tools(self.d)

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_numbers_lines_from_offset(self):
        out = self.t.run("Read", {"file_path": "log.txt", "offset": 5, "limit": 2}).splitlines()
        self.assertEqual(out, ["     5\tline 5", "     6\tline 6"])

    def test_read_refuses_a_result_over_the_cap(self):
        (self.d / "big.txt").write_text(("x" * 1500 + "\n") * 100)
        self.assertIn("over the", self.t.run("Read", {"file_path": "big.txt"}))

    def test_outside_the_folder_is_refused(self):
        self.assertIn("outside the folder", self.t.run("Read", {"file_path": "/etc/hostname"}))
        self.assertIn("outside the folder", self.t.run("Read", {"file_path": "../x"}))

    def test_grep_modes(self):
        self.assertEqual(self.t.run("Grep", {"pattern": "sleep"}), "log.txt")
        self.assertEqual(self.t.run("Grep", {"pattern": "sleep", "output_mode": "count"}), "log.txt:10")
        self.assertEqual(self.t.run("Grep", {"pattern": "sleep", "output_mode": "content", "head_limit": 1}),
                         "log.txt:10:line 10 time.sleep")

    def test_inputs_are_read_only_and_notes_work(self):
        self.assertIn("read-only", self.t.run("Write", {"file_path": "log.txt", "content": "x"}))
        self.t.run("Write", {"file_path": "notes/a.md", "content": "one two"})
        self.t.run("Edit", {"file_path": "notes/a.md", "old_string": "two", "new_string": "three"})
        self.assertEqual((self.d / "notes/a.md").read_text(), "one three")
        self.assertIn("notes/a.md", self.t.run("Glob", {"pattern": "notes/*"}))


class LoopTest(unittest.TestCase):
    def test_runs_tools_until_a_plain_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = aa.work("c9", "savant", root)
            d.mkdir(parents=True)
            (d / "log.txt").write_text("a\nb\n")
            script = [call("Read", file_path="log.txt"), call("Write", file_path="answer.txt", content="### END"),
                      text("done")]
            llm = FakeLLM(lambda m, t, a, s, p: script.pop(0))
            tot = aa.run_savant("c9", root, llm=llm)
            self.assertEqual((tot["turns"], tot["tool_calls"], tot["end"]), (3, 2, "done"))
            self.assertEqual((d / "answer.txt").read_text(), "### END")
            tr = [json.loads(x) for x in (d.parent / "transcript.jsonl").read_text().splitlines()]
            self.assertEqual([c["name"] for c in tr[0]["calls"]], ["Read"])

    def test_preloaded_trace_stays_in_context_after_tool_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            work = aa.work("c9", "savant", root)
            work.mkdir(parents=True)
            (work / "log.txt").write_text("first turn\nlast turn\n")
            content = "Audit the complete trace.\nfirst turn\nlast turn\n"
            replies = iter([call("Read", file_path="log.txt", limit=1), text("done")])

            def policy(messages, tools, agent, step, purpose):
                self.assertEqual(messages[0], {"role": "user", "content": content})
                self.assertEqual(purpose, "test-preload")
                return next(replies)

            result = aa.run_savant("c9", root, FakeLLM(policy), content=content, purpose="test-preload",
                                   context_limit=4_000_000)
            self.assertEqual((result["turns"], result["tool_calls"], result["end"]), (2, 1, "done"))


if __name__ == "__main__":
    unittest.main()
