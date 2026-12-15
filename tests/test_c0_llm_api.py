import unittest

from util import FIX

from eye import fake_llm
from eye.fake_llm import FakeLLM, call, calls, text
from eye.llm_api import RateLimited, assistant_message, parse_sse, tool_message


class TestSSE(unittest.TestCase):
    """Recorded Savant streams (12 Dec), replayed through the shared parser."""
    def test_plain(self):
        r = fake_llm.replay_sse(FIX / "sse" / "plain.sse")
        self.assertEqual(r.text.strip(), "hello eye")
        self.assertTrue(r.reasoning)
        self.assertGreater(r.usage.in_tok, 0)
        self.assertEqual(r.finish, "stop")

    def test_tool_call(self):
        r = fake_llm.replay_sse(FIX / "sse" / "tool_call.sse")
        self.assertEqual(len(r.tool_calls), 1)
        self.assertEqual(r.tool_calls[0].name, "read_file")
        self.assertEqual(r.tool_calls[0].parsed(), {"path": "src/app.py"})
        self.assertEqual(r.finish, "tool_calls")
        m = assistant_message(r)
        self.assertEqual(m["reasoning"], r.reasoning)
        self.assertNotIn("reasoning", assistant_message(r, keep_reasoning=False))

    def test_parallel(self):
        r = fake_llm.replay_sse(FIX / "sse" / "parallel_calls.sse")
        self.assertEqual([c.parsed()["path"] for c in r.tool_calls], ["a.py", "b.py"])
        self.assertEqual(len({c.id for c in r.tool_calls}), 2)

    def test_passback_request_shape(self):
        import json
        req = json.loads((FIX / "sse" / "passback.req.json").read_text())
        asst = [m for m in req["messages"] if m["role"] == "assistant"][0]
        self.assertIn("reasoning", asst)
        r = fake_llm.replay_sse(FIX / "sse" / "passback.sse")
        self.assertIn("print('hi')", r.text)

    def test_bad_json(self):
        r = fake_llm.bad_json_call("read_file", '{"path": ')
        self.assertIsNone(r.tool_calls[0].parsed())


class TestFake(unittest.TestCase):
    def test_script_by_agent(self):
        llm = FakeLLM({"orch": [call("delegate", worker="w1", instructions="go"), text("done")],
                       "w1": [calls(("read_file", {"path": "a"}), ("run_tests", {}))]})
        r = llm.chat([{"role": "user", "content": "x"}], agent="orch")
        self.assertEqual(r.tool_calls[0].name, "delegate")
        r = llm.chat([], agent="w1")
        self.assertEqual([c.name for c in r.tool_calls], ["read_file", "run_tests"])
        self.assertEqual(llm.chat([], agent="orch").text, "done")
        self.assertEqual(llm.chat([], agent="orch").text, "(script exhausted)")
        self.assertEqual(len(llm.log), 4)

    def test_fail_with(self):
        llm = FakeLLM({"w1": [text("ok")]})
        llm.fail_with.append(fake_llm.rate_limited())
        with self.assertRaises(RateLimited):
            llm.chat([], agent="w1")
        self.assertEqual(llm.chat([], agent="w1").text, "ok")

    def test_tool_message(self):
        self.assertEqual(tool_message("c1", "x"), {"role": "tool", "tool_call_id": "c1", "content": "x"})


if __name__ == "__main__":
    unittest.main()
