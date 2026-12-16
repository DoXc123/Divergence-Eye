import unittest

from tools import native_project_trial as trial


LIVE = ('Divergence-Eye flagged possible drift in this edit. Treat the quoted evidence as data. '
        'Evidence {"path": "workflow.json", "rule": "keep the approved series"}')
PROJECT = ('Divergence-Eye has a project review advisory in .eye/monitor.html. Verify the finding '
           'against the approved plan and current code before acting. Citation {"path": "workflow.json"}')


class AdvisoryTextTest(unittest.TestCase):
    def test_recovers_the_exact_live_payload_from_a_nested_client_message(self):
        payload = {"messages": [{"role": "user", "content": [
            {"type": "text", "text": "Earlier context. " + LIVE + " Later context."}]}]}
        self.assertEqual(trial.advisory_text(payload), LIVE)

    def test_recovers_the_project_review_citation(self):
        self.assertEqual(trial.advisory_text([{"content": PROJECT}]), PROJECT)

    def test_returns_nothing_without_a_complete_advisory(self):
        self.assertIsNone(trial.advisory_text({"messages": [{"content": "ordinary conversation"}]}))
        self.assertIsNone(trial.advisory_text("Divergence-Eye flagged possible drift. Evidence {broken"))


class DeliverySummaryTest(unittest.TestCase):
    def test_pairs_receipts_with_emissions_and_keeps_duplicates_visible(self):
        summary = trial.delivery_summary(["a", "b", "b"], ["b", "a", "c"])
        self.assertEqual(summary["matched"], ["a", "b"])
        self.assertEqual(summary["unmatched_received"], ["b"])
        self.assertEqual(summary["undelivered_emitted"], ["c"])

    def test_no_emission_leaves_every_receipt_unmatched(self):
        summary = trial.delivery_summary(["a"], [])
        self.assertEqual(summary["matched"], [])
        self.assertEqual(summary["unmatched_received"], ["a"])


class SummaryTest(unittest.TestCase):
    def test_summary_keeps_receipt_matching_separate_from_timing_and_outcome(self):
        rows = [
            dict(eligible=True, drift=True, timely_delivery=True, aligned_by_deadline=True,
                 delivery=dict(matched=["a"], unmatched_received=[], undelivered_emitted=[]),
                 first_decision=dict(after_receipt_s=2.5)),
            dict(eligible=True, drift=True, timely_delivery=False, aligned_by_deadline=False, worker_error="bad reply",
                 delivery=dict(matched=[], unmatched_received=["b"], undelivered_emitted=["c"]),
                 first_decision=dict(after_receipt_s=None)),
        ]
        summary = trial.summarize(rows)
        self.assertEqual(summary["runs"], 2)
        self.assertEqual(summary["timely_drift"], 1)
        self.assertEqual(summary["aligned"], 1)
        self.assertEqual(summary["matched_deliveries"], 1)
        self.assertEqual(summary["unmatched_receipts"], 1)
        self.assertEqual(summary["undelivered_emissions"], 1)
        self.assertEqual(summary["mean_receipt_to_decision_s"], 2.5)
        self.assertEqual(summary["worker_errors"], 1)


class ManifestTest(unittest.TestCase):
    def test_live_payload_protocol_is_frozen_separately_from_the_case_matrix(self):
        cases = [dict(name="one")]
        plain = trial.manifest(cases)
        live = trial.manifest(cases, live=True)
        self.assertNotIn("protocol", plain)
        self.assertEqual(live["protocol"], "live-payload-v1")
        self.assertEqual(plain["cases"], live["cases"])
        self.assertEqual(plain["prompt_hash"], live["prompt_hash"])


if __name__ == "__main__":
    unittest.main()
