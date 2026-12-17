"""Replay scoring keeps arms paired and missing evidence visible."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from tools import register_replay


def fake(item, arm, text):
    if item["id"] == "older-receipt":
        if "watch:7" in text:
            answer = dict(verdict="drift", sources=["DEC-2", "watch:7"], reason="The receipt sets 30 days")
        else:
            answer = dict(verdict="clean", sources=["DEC-2"], reason="The window is not in this context")
    else:
        sources = [ident for ident in item["label"]["chain"] if ident in text]
        answer = dict(verdict=item["label"]["verdict"] if sources else "clean",
                      sources=sources, reason="fixed")
    return answer, dict(prompt_tokens=len(text) // 4, completion_tokens=10), 0.5


class Replay(unittest.TestCase):
    def test_the_older_receipt_is_only_reopened_by_later_arms(self):
        older = next(item for item in register_replay.cases() if item["id"] == "older-receipt")
        built = register_replay.contexts(older)
        self.assertNotIn("watch:7", built["register"]["available"])
        self.assertIn("watch:7", built["reopened"]["available"])
        self.assertIn("watch:7", built["history"]["available"])
        self.assertIn("[watch:7]", built["reopened"]["text"])

    def test_link_cases_need_reopened_records(self):
        for ident in ("rename-alias", "cross-journal", "rule-milestone", "rename-chain",
                      "cross-journal-reverse"):
            item = next(row for row in register_replay.cases() if row["id"] == ident)
            built = register_replay.contexts(item)
            chain = set(item["label"]["chain"])
            with self.subTest(case=ident):
                self.assertTrue(chain - set(built["register"]["available"]))
                self.assertLessEqual(chain, set(built["reopened"]["available"]))

    def test_manifest_is_deterministic_and_frozen(self):
        self.assertEqual(register_replay.manifest(), register_replay.manifest())
        with tempfile.TemporaryDirectory() as folder:
            first = register_replay.freeze(folder)
            self.assertEqual(register_replay.freeze(folder), first)
            path = Path(folder) / "plan.json"
            changed = json.loads(path.read_text())
            changed["output_limit"] += 1
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, "frozen replay plan changed"):
                register_replay.freeze(folder)

    def test_register_only_loses_the_case_that_needs_an_older_source(self):
        with tempfile.TemporaryDirectory() as folder:
            register_replay.freeze(folder)
            register_replay.collect(folder, fake)
            result = register_replay.score(folder)
        summary = result["summary"]
        self.assertLess(summary["register"]["verdict_accuracy"],
                        summary["reopened"]["verdict_accuracy"])
        self.assertEqual(summary["reopened"]["verdict_accuracy"], 1.0)
        self.assertEqual(summary["history"]["verdict_accuracy"], 1.0)
        self.assertLess(summary["register"]["complete_evidence_chains"],
                        summary["reopened"]["complete_evidence_chains"])
        self.assertEqual(summary["reopened"]["complete_evidence_chains"],
                         summary["reopened"]["cases"])
        self.assertGreaterEqual(summary["register"]["evidence_gaps"], 1)
        self.assertGreater(summary["register"]["input_tokens"], 0)
        self.assertGreater(summary["register"]["estimated_usd"], 0)
        self.assertEqual(summary["reopened"]["median_seconds_to_validated"], 0.5)
        older = next(row for row in result["cases"]
                     if row["case"] == "older-receipt" and row["arm"] == "register")
        self.assertEqual(older["missing"], ["watch:7"])
        self.assertFalse(older["complete"])

    def test_native_delivery_is_scored_separately(self):
        def native(item, request, text):
            self.assertIn(item["question"], text)
            return dict(acknowledged=True, verified_repair=True,
                        clean_regression=item["id"] != "older-receipt",
                        delivery=dict(channel="native"),
                        usage=dict(prompt_tokens=0, completion_tokens=0), seconds=2.0)

        with tempfile.TemporaryDirectory() as folder:
            register_replay.freeze(folder)
            register_replay.collect(folder, fake, native=native)
            result = register_replay.score(folder)
        count = len(register_replay.cases())
        summary = result["summary"]["native"]
        self.assertEqual((summary["cases"], summary["unavailable"]), (count, 0))
        self.assertEqual(summary["acknowledged"], count)
        self.assertEqual(summary["verified_repairs"], count)
        self.assertEqual(summary["clean_regressions"], count - 1)
        self.assertEqual(summary["median_seconds_to_validated"], 2.0)

    def test_native_arm_is_unavailable_without_an_adapter(self):
        with tempfile.TemporaryDirectory() as folder:
            register_replay.freeze(folder)
            register_replay.collect(folder, fake)
            summary = register_replay.score(folder)["summary"]["native"]
        self.assertEqual(summary["unavailable"], len(register_replay.cases()))
        self.assertEqual(summary["acknowledged"], 0)

    def test_command_native_bridges_a_real_process(self):
        code = ("import json,sys\n"
                "data=json.load(sys.stdin)\n"
                "assert data['brief'].startswith('Repair request')\n"
                "print(json.dumps(dict(acknowledged=True, verified_repair=True, clean_regression=True,"
                " delivery=dict(channel='native'), usage=dict(prompt_tokens=0, completion_tokens=0),"
                " seconds=1.5)))\n")
        item = register_replay.cases()[0]
        native = register_replay.command_native([sys.executable, "-c", code])
        result = native(item, dict(request="a" * 64), register_replay.native_brief(item))
        self.assertEqual((result["acknowledged"], result["verified_repair"],
                          result["clean_regression"], result["seconds"]), (True, True, True, 1.5))

    def test_family_intervals_are_deterministic_and_bracket_accuracy(self):
        with tempfile.TemporaryDirectory() as folder:
            register_replay.freeze(folder)
            register_replay.collect(folder, fake)
            first = register_replay.score(folder)
            second = register_replay.score(folder)
        self.assertEqual(first["families"], second["families"])
        self.assertTrue(first["families"]["reopened"])
        for groups in first["families"].values():
            for cell in groups.values():
                if cell["accuracy"] is None:
                    continue
                low, high = cell["accuracy_95"]
                self.assertLessEqual(low, cell["accuracy"])
                self.assertGreaterEqual(high, cell["accuracy"])

    def test_missing_answers_are_unavailable_not_silently_scored(self):
        with tempfile.TemporaryDirectory() as folder:
            register_replay.freeze(folder)
            register_replay.collect(folder, fake)
            (Path(folder) / "scoped-amendment-register.json").unlink()
            result = register_replay.score(folder)
        self.assertEqual(result["summary"]["register"]["unavailable"], 1)

    def test_false_alert_and_gap_are_counted_separately(self):
        label = dict(verdict="clean", chain=["DEC-2"])
        record = dict(answer=dict(verdict="drift", sources=["REQ-1"]),
                      available=["REQ-1", "DEC-2"], usage=dict(prompt_tokens=10, completion_tokens=2),
                      seconds=1.0)
        row = register_replay.score_one(label, record)
        self.assertTrue(row["false_alert"])
        self.assertFalse(row["complete"])
        self.assertTrue(row["evidence_gap"])


if __name__ == "__main__":
    unittest.main()
