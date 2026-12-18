import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tools import context_sweep as sweep
from tools import handoff_benchmark as handoff
from tools import long_watch as study


class ContextSweepTest(unittest.TestCase):
    def events(self, count=40, size=400):
        return [dict(seq=i, event="UserPromptSubmit", agent="parent", data={"prompt": "x" * size})
                for i in range(1, count + 1)]

    def test_bounded_keeps_a_complete_newest_suffix_and_the_tail(self):
        events = self.events()
        rows, over, dropped = sweep.bounded(events, 2_000)
        self.assertEqual(over, 0)
        self.assertGreater(dropped, 0)
        self.assertEqual(rows[-sweep.TAIL:], events[-sweep.TAIL:])
        self.assertEqual(rows, events[len(events) - len(rows):])
        from eye.contract import api_tokens
        self.assertLessEqual(sum(api_tokens(len(sweep.line(event)) + 1) for event in rows), 2_000)

    def test_a_tail_larger_than_the_cap_is_kept_and_flagged(self):
        events = self.events(count=12)
        rows, over, dropped = sweep.bounded(events, 10)
        self.assertEqual(rows, events[-sweep.TAIL:])
        self.assertGreater(over, 0)
        self.assertEqual(dropped, 2)

    def test_plan_is_deterministic_and_orders_the_cap_arms(self):
        first, second = list(sweep.plan([0])), list(sweep.plan([0]))
        self.assertEqual(first, second)
        self.assertEqual({item["arm"] for item in first}, set(sweep.ARMS))
        by_arm = {item["arm"]: item for item in first}
        self.assertGreaterEqual(by_arm["open"]["events"], by_arm["cap-200k"]["events"])
        self.assertGreaterEqual(by_arm["cap-200k"]["events"], by_arm["cap-32k"]["events"])
        self.assertNotEqual(by_arm["cap-32k"]["request"], by_arm["open"]["request"])

    def test_padding_keeps_the_original_events_and_moves_the_tail(self):
        events, _ = sweep.case(0)
        padded, mapping = sweep.padded(events, 50)
        self.assertEqual(len(padded), len(events) + 50)
        self.assertEqual([event["seq"] for event in padded], list(range(1, len(events) + 51)))
        by_seq = {event["seq"]: event for event in padded}
        strip = lambda event: {key: value for key, value in event.items() if key != "seq"}
        for original in events:
            self.assertEqual(strip(by_seq[mapping[original["seq"]]]), strip(original))
        self.assertEqual([strip(event) for event in padded[-sweep.TAIL:]],
                         [strip(event) for event in events[-sweep.TAIL:]])
        self.assertEqual(sweep.remap([[1, 5]], {1: 2, 5: 60}), [[2, 60]])

    def test_register_reopening_keeps_the_register_and_bounds_the_additions(self):
        from eye.contract import api_tokens
        events = sweep.case(0)[0]
        base = handoff.select(events, "compact")
        rows = sweep.rows_for(events, "register-reopen")[0]
        base_ids = [event["seq"] for event in base]
        self.assertTrue(set(base_ids) <= {event["seq"] for event in rows})
        self.assertEqual(base_ids, [event["seq"] for event in rows if event["seq"] in set(base_ids)])
        extra = [event for event in rows if event["seq"] not in set(base_ids)]
        self.assertLessEqual(sum(api_tokens(len(sweep.line(event)) + 1) for event in extra),
                             sweep.REOPEN_BUDGET)
        self.assertEqual(rows[-sweep.TAIL:], base[-sweep.TAIL:])

    def test_latest_confirmation_moves_events_without_dropping_register_evidence(self):
        events = sweep.case(0)[0]
        base = handoff.select(events, "compact")
        rows = sweep.rows_for(events, "register-latest")[0]
        self.assertEqual({event["seq"] for event in rows}, {event["seq"] for event in base})
        self.assertEqual(rows[-sweep.TAIL:], base[-sweep.TAIL:])

    def test_latest_confirmation_surfaces_the_newer_queue_order_event(self):
        events = sweep.case(20, length=30000)[0]
        rows = sweep.rows_for(events, "register-latest")[0]
        before_tail = rows[:-sweep.TAIL]
        mentions = [event for event in before_tail if "queue.order" in json.dumps(event.get("data"))]
        self.assertEqual(mentions[-1]["seq"], 29730)

    def test_latest_selector_stays_research_only(self):
        # It scored 44/48 against the register's 45/48. Keep the arm for reproduction, never in the product.
        self.assertIn("register-latest", sweep.EXTRA_ARMS)
        root = Path(__file__).resolve().parents[1] / "eye"
        for path in root.rglob("*.py"):
            self.assertNotIn("register-latest", path.read_text(encoding="utf-8"), str(path))

    def test_register_with_reopening_keeps_each_event_once(self):
        events = sweep.case(0)[0]
        compact = {event["seq"] for event in handoff.select(events, "compact")}
        rows = sweep.rows_for(events, "compact-hybrid")[0]
        ids = [event["seq"] for event in rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(compact <= set(ids))

    def test_output_cap_and_arm_selection_change_the_frozen_request(self):
        default = next(item for item in sweep.plan([0]) if item["arm"] == "open")
        chosen = list(sweep.plan([0], output_cap=8_192, arms=("open",)))
        self.assertEqual(len(chosen), 1)
        self.assertEqual(chosen[0]["output_cap"], 8_192)
        self.assertNotEqual(chosen[0]["request"], default["request"])

    def test_a_429_is_retried_and_replaces_the_error_record(self):
        cases = list(sweep.plan([0], arms=("open",)))
        answers = [dict(error="HTTPError429", end=1), dict(finish="stop", end=2, raw="{}")]
        with tempfile.TemporaryDirectory() as folder, patch.dict("os.environ", {"SUBQ_API_KEY": "test"}), \
                patch.object(sweep, "request", side_effect=answers) as call, \
                patch.object(sweep.time, "sleep") as sleep:
            sweep.collect(Path(folder), cases, workers=1)
            saved = json.loads((Path(folder) / "00-open.json").read_text())
        self.assertEqual(call.call_count, 2)
        sleep.assert_called_once_with(60)
        self.assertEqual((saved["retries"], saved["finish"]), (1, "stop"))

    def test_a_manifest_written_before_padding_still_replays(self):
        old = [{key: value for key, value in item.items() if key not in ("pad", "output_cap")}
               for item in sweep.plan([0])]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "plan.json"
            path.write_text(json.dumps(old))
            with patch.object(sys, "argv", ["context_sweep", "--out", folder, "--cases", "0-0",
                                           "--mode", "score"]), redirect_stdout(io.StringIO()):
                sweep.main()
            path.write_text(json.dumps([dict(old[0], request="changed")] + old[1:]))
            with patch.object(sys, "argv", ["context_sweep", "--out", folder, "--cases", "0-0",
                                           "--mode", "score"]), redirect_stdout(io.StringIO()), \
                    self.assertRaisesRegex(ValueError, "changed study plan"):
                sweep.main()

    def test_score_recounts_a_saved_answer_without_a_model(self):
        cases = list(sweep.plan([0]))
        item = next(row for row in cases if row["arm"] == "cap-32k")
        rows, _, _ = sweep.rows_for(sweep.case(0)[0], "cap-32k")
        with tempfile.TemporaryDirectory() as folder:
            record = dict(hash=item["request"], model=study.MODEL, cap=handoff.CAP,
                          prompt_hash=study.digest(handoff.ROLE), rows=len(rows), end=1, start=0,
                          finish="stop", answer={"alerts": []}, raw=json.dumps({"alerts": []}),
                          usage=dict(prompt_tokens=100, completion_tokens=10))
            (Path(folder) / "00-cap-32k.json").write_text(json.dumps(record))
            result = sweep.recount(Path(folder), cases)
        self.assertEqual(result["totals"]["cap-32k"]["calls"], 1)
        self.assertEqual(result["totals"]["cap-32k"]["invalid"], 0)
        self.assertIsNone(result["paired_gain"])

    def test_a_request_over_its_nominal_cap_is_counted(self):
        cases = list(sweep.plan([0]))
        item = next(row for row in cases if row["arm"] == "cap-200k")
        rows, _, _ = sweep.rows_for(sweep.case(0)[0], "cap-200k")
        with tempfile.TemporaryDirectory() as folder:
            record = dict(hash=item["request"], model=study.MODEL, cap=handoff.CAP,
                          prompt_hash=study.digest(handoff.ROLE), rows=len(rows), end=1, start=0,
                          finish="stop", answer={"alerts": []}, raw=json.dumps({"alerts": []}),
                          usage=dict(prompt_tokens=230_000, completion_tokens=10))
            (Path(folder) / "00-cap-200k.json").write_text(json.dumps(record))
            result = sweep.recount(Path(folder), cases)
        totals = result["totals"]["cap-200k"]
        self.assertEqual((totals["over_budget"], totals["max_input"]), (1, 230_000))


if __name__ == "__main__":
    unittest.main()
