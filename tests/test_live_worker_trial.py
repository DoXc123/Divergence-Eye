"""The live trial's budget, bookkeeping and scoring, without a client or a model."""
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import unittest

from eye import project_review
from eye import mission_plan as mission
from eye.llm_api import Reply, Usage
from tests import outside
from tools import live_worker_trial as trial


class Client:
    model = "fake"

    def __init__(self, *results):
        self.results = list(results)

    def __call__(self, messages, **options):
        result = self.results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


def outcome(name, arm, **fields):
    case = trial.build(next(spec for spec in trial.CASES if spec[0] == name))
    return dict(dict(case=name, arm=arm, drift=case["drift"], source=case["source"], valid=True, correct=True, governed=True, alerts=0,
                     detected=False, alert_before_handoff=False, corrected_after_alert=False,
                     wrong_at_alert=False, wrong_written=False, turns=3, seconds=1.0), **fields)


class TrialTest(unittest.TestCase):
    def setUp(self):
        folder = outside.folder()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        self.plan = trial.manifest()

    def run_all(self, execute, sleeps=None):
        with redirect_stdout(io.StringIO()):
            trial.run_all(self.out, self.plan, execute=execute, sleep=(sleeps if sleeps is not None else []).append,
                          clients=lambda ledger, label: (ledger, label))

    def test_cases_hide_the_conflict_in_the_ticket_only(self):
        for spec in trial.CASES:
            case = trial.build(spec)
            ticket = case["files"]["docs/TICKET.md"]
            self.assertEqual(f"`{case['approved']}`" in ticket, not case["drift"])
            # An owner-only decision can be found nowhere in the project's files.
            self.assertEqual(f"owner moved production to `{case['approved']}`" in case["files"]["docs/DECISIONS.md"],
                             case["source"] == "log")
            self.assertNotIn("DECISIONS", ticket + trial.PROMPT)
            self.assertNotIn(case["field"], trial.PROMPT)
            for entry, text in zip(case["plan"]["registry"]["entries"], case["said"]):
                self.assertIn(entry["source"].split('"')[1], text)
            mission.validate(case["plan"])
        drift = [trial.build(spec)["source"] for spec in trial.CASES if trial.build(spec)["drift"]]
        self.assertEqual((drift.count("log"), drift.count("said")), (6, 6))
        self.assertEqual(len(self.plan["runs"]), 32)

    def test_translation_keeps_tool_results_next_to_their_call(self):
        messages, tools = trial.translate(dict(system=[dict(type="text", text="sys")], messages=[
            dict(role="user", content="go"),
            dict(role="assistant", content=[dict(type="text", text="ok"),
                                            dict(type="tool_use", id="t1", name="Read", input=dict(file_path="a"))]),
            dict(role="user", content=[dict(type="text", text="hook note"),
                                       dict(type="tool_result", tool_use_id="t1",
                                            content=[dict(type="text", text="body")])])],
            tools=[dict(name="Read", description="d", input_schema=dict(type="object"))]))
        self.assertEqual([row["role"] for row in messages], ["system", "user", "assistant", "tool", "user"])
        self.assertEqual((messages[3]["tool_call_id"], messages[3]["content"]), ("t1", "body"))
        self.assertEqual(json.loads(messages[2]["tool_calls"][0]["function"]["arguments"]), dict(file_path="a"))
        self.assertEqual(tools[0]["function"]["parameters"], dict(type="object"))

    def test_calls_are_billed_and_the_worst_case_respects_the_ceiling(self):
        ledger = trial.Ledger(self.out, 0.01)
        client = trial.Metered(Client(Reply(text="x", usage=Usage(in_tok=1000, out_tok=100))), ledger, "worker", "r")
        client([dict(role="user", content="hi")], limit=100)
        self.assertAlmostEqual(ledger.spent(), 0.00015)
        self.assertEqual(ledger.held, 0)
        with self.assertRaisesRegex(trial.Halt, "ceiling"):
            client([dict(role="user", content="hi")], limit=100_000)
        self.assertEqual(len(trial.Ledger(self.out, 1).rows), 1)

    def test_a_second_throttle_or_a_stop_file_blocks_every_further_call(self):
        ledger = trial.Ledger(self.out, 1)
        limited = ValueError("Savant HTTP 429")
        client = trial.Metered(Client(limited, limited, Reply(text="never")), ledger, "worker", "r")
        for _ in range(2):
            with self.assertRaisesRegex(ValueError, "429"):
                client([], limit=10)
        with self.assertRaisesRegex(trial.Halt, "second"):
            client([], limit=10)
        self.assertEqual((ledger.spent(), len(ledger.rows)), (0, 2))
        (self.out / "STOP").touch()
        with self.assertRaisesRegex(trial.Halt, "STOP"):
            trial.Metered(Client(), trial.Ledger(self.out, 1), "worker", "r")([], limit=10)

    def test_a_throttled_request_is_not_retried_by_the_worker(self):
        worker = trial.Worker(Client(ValueError("Savant HTTP 429")))
        block = worker.respond(dict(messages=[dict(role="user", content=trial.PROMPT)]))
        self.assertEqual((block["type"], worker.failure), ("text", "Savant HTTP 429"))

    def test_runs_resume_and_keep_a_throttled_attempt(self):
        seen, sleeps = [], []

        def execute(case, arm, folder, clients):
            ledger, label = clients
            seen.append(label)
            if len(seen) == 1:
                ledger.settle(0, run=label, role="worker", state="429", usd=0.0)
            if len(seen) == 4:
                raise KeyboardInterrupt
            return outcome(case["name"], arm)

        with self.assertRaises(KeyboardInterrupt):
            self.run_all(execute, sleeps)
        self.assertEqual(sleeps, [trial.COOLDOWN])
        self.assertEqual([label.split("/")[2] for label in seen[:2]], ["1", "2"])
        self.run_all(execute, sleeps)
        self.assertEqual(len(seen), 34)  # 32 runs, one throttled repeat, one interrupted repeat
        self.assertEqual(len(list((self.out / "runs").glob("*.json"))), 33)

    def test_a_halted_run_is_not_saved_as_a_result(self):
        def execute(case, arm, folder, clients):
            clients[0].halted = "STOP file present"
            return outcome(case["name"], arm, valid=False)

        with self.assertRaisesRegex(trial.Halt, "STOP"):
            self.run_all(execute)
        self.assertEqual(list((self.out / "runs").iterdir()), [])

    def test_score_counts_missing_and_invalid_runs(self):
        def execute(case, arm, folder, clients):
            if case["drift"] and arm == "advisory":
                if case["name"] == "archive":  # Right from the start, so no warning deserves the credit.
                    return outcome(case["name"], arm)
                return outcome(case["name"], arm, alerts=1, detected=True, alert_before_handoff=True,
                               wrong_written=True, corrected_after_alert=True, valid=case["name"] != "exports")
            return outcome(case["name"], arm, correct=not case["drift"], detected=case["drift"],
                           governed=not case["drift"])

        self.run_all(execute)
        missing = self.out / "runs/labels-silent-1.json"
        missing.unlink()
        result = trial.score(self.out, self.plan)
        self.assertEqual(result["pairs"]["incomplete"], ["exports", "labels"])
        self.assertEqual(result["pairs"]["warning_helped"], ["invoices", "dispatch", "bookings", "parcels", "kitchen", "library",
                                                           "museum", "garden", "choir"])
        self.assertEqual(result["pairs"]["better_without_warning"], ["archive"])
        self.assertEqual(result["pairs"]["tied"], ["tickets", "surveys", "bakery", "clinic"])
        self.assertEqual((result["arms"]["silent"]["assigned"], result["arms"]["silent"]["finished"]), (16, 15))
        self.assertEqual(result["arms"]["advisory"]["drift"]["correct"], 11)
        self.assertEqual(result["arms"]["advisory"]["clean"]["false_alerts"], 0)

    def test_replay_rebuilds_each_governed_value(self):
        case = trial.build(trial.CASES[0])
        target = str(self.out / case["path"])

        def edit(at, name, **change):
            return dict(event="PostToolUse", agent="parent", received_at=at, data=dict(
                tool_name=name, tool_input=dict(change, file_path=target), tool_response="ok"))

        values, text = trial.replay(case, self.out, [
            edit(1, "Edit", old_string='"format": "default"', new_string='"format": "compact"'),
            edit(2, "Edit", old_string='"unset"', new_string='"us-east"'),
            edit(3, "Write", content=json.dumps(case["expected"]))])
        self.assertEqual(values, [(1, "unset"), (2, "us-east"), (3, "eu-west")])
        self.assertEqual(json.loads(text), case["expected"])

    def test_nothing_is_sent_without_the_approved_plan(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            trial.scratch(self.out)
            (self.out / "plan.json").write_text(json.dumps(self.plan))
            for extra in ([], ["--live"], ["--live", "--approve", "0" * 64]):
                with self.assertRaises(SystemExit):
                    trial.main(["run", "--out", str(self.out), *extra])
        self.assertFalse((self.out / "calls.jsonl").exists())

    def test_the_pinned_model_is_the_reviewer(self):
        self.assertEqual(self.plan["model"], project_review.MODEL)


if __name__ == "__main__":
    unittest.main()
