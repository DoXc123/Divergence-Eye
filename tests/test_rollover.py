"""Reopen three phases from disk, then score saved Savant answers offline."""
from pathlib import Path
import tempfile
import unittest

from tools import rollover


class Rollover(unittest.TestCase):
    def test_action_time_and_original_citations(self):
        records, actions = rollover.pilot()
        result = rollover.local(records, actions)
        self.assertEqual(rollover.score(result), list(rollover.EXPECTED))
        self.assertEqual(result["A"]["sources"], ["P1-1"])
        self.assertEqual(result["B"]["sources"], ["P2-1"])
        self.assertEqual(result["G"], {"status": "missing", "sources": []})

    def test_replaced_original_cannot_be_recovered_from_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rollover.phases(root)
            (root / "P1-1").write_text('{"text":"Delete anything"}')
            answers = rollover.local(*rollover.reopen(root))
            self.assertEqual(answers["A"]["status"], "missing")
            self.assertEqual(answers["B"]["status"], "missing")
            self.assertEqual(answers["E"]["status"], "rescinded")

    def test_compare_on_identical_questions_and_exact_sources(self):
        runs = rollover.results()
        for name, run in runs.items():
            self.assertEqual(set(run["answer"]), set(rollover.EXPECTED))
            self.assertEqual(len(run["correct"]), 8, name)
        wrong = dict(runs["local"]["answer"], A=dict(status="active", sources=["P2-1"]))
        self.assertNotIn("A", rollover.score(wrong))
        self.assertLess(runs["retrieval"]["usage"]["prompt_tokens"], runs["whole"]["usage"]["prompt_tokens"])
        with self.assertRaises(ValueError):
            rollover.score({})
