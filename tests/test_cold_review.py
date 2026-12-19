import contextlib
import io
import json
import unittest
from unittest.mock import patch

from eye import register_build
from eye.llm_api import Reply
from tools import cold_review, second_schema_trial


class ColdReview(unittest.TestCase):
    def test_perfect_and_careless_answers_score_as_expected(self):
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            cold_review.selftest()
        self.assertEqual(shown.getvalue(), "ok\n")

    def test_the_windowed_reader_sees_past_values_and_every_part(self):
        seen, case = [], cold_review.fresh("library")
        case["messages"] = case["messages"][:2400]
        first = next(event for event in case["events"] if event["kind"] == "set")

        def client(messages, **options):
            packet = json.loads(messages[1]["content"])
            seen.append(packet)
            if "changes" in packet:
                return Reply(text=json.dumps(dict(changes=[])))
            if "owner_messages" in packet:
                return Reply(text=json.dumps(dict(queries=[])))
            fix = dict(action="set", rule="first", scope=["*"], context="", target="", keeps_exceptions=True, reason="")
            by_id = {row["id"]: row["text"] for row in packet["messages"] if row["who"] == "owner"}
            rows = [dict(fix, message=first["ids"][0], text=first["quote"], quote=first["quote"])] \
                if first["ids"][0] in by_id else []
            if not rows and not any(row["state"] == "superseded" for row in packet["register"]):
                key, text = next(iter(by_id.items()))
                rows = [dict(fix, message=key, text="A later rule stands.", quote=text[:30])]
            return Reply(text=json.dumps(dict(corrections=rows, unclear=[])))

        self.addCleanup(setattr, second_schema_trial.show, "history", False)
        with patch.object(register_build, "current", register_build.current):
            _, stats = cold_review.review(case, cold_review.changes(cold_review.fresh("library")), "windows", client)
        self.assertIn("superseded", [row["state"] for packet in seen for row in packet.get("register", [])])
        shown = {row["id"] for packet in seen for row in packet.get("messages", [])}
        self.assertEqual(shown, {row["id"] for row in case["messages"]})
        self.assertEqual(seen[-1]["rules"][-1]["replaced"], [first["quote"]])
        self.assertGreater(stats["calls"], 2)

    def test_a_check_after_one_long_read_sends_only_the_register(self):
        case, seen = cold_review.fresh("library"), []
        rows = cold_review.changes(case)
        first = next(event for event in case["events"] if event["kind"] == "set")
        rule = dict(action="set", rule="first", scope=["*"], context="", target="", keeps_exceptions=True, reason="",
                    message=first["ids"][0], text=first["quote"], quote=first["quote"])
        replies = [dict(corrections=[], unclear=[]), dict(corrections=[rule], unclear=[]), dict(changes=[])]

        def client(messages, **options):
            seen.append(messages[1]["content"])
            return Reply(text=json.dumps(replies[len(seen) - 1]))

        cold_review.review(case, rows, "register", client)
        self.assertEqual([len(text) > 4_000_000 for text in seen], [True, True, False])
        self.assertLess(len(seen[-1]), 5_000)
        self.assertNotIn('"messages"', seen[-1])


if __name__ == "__main__":
    unittest.main()
