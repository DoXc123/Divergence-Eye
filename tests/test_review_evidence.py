"""Offline checks for the follow-up review and the token ledger."""
import unittest

from tools import alert_review, economics


class ReviewEvidence(unittest.TestCase):
    def test_usage_and_cache(self):
        results = economics.report()
        self.assertEqual(results["retrieval"]["full"]["usd"], 2.40507586)
        self.assertEqual(results["retrieval"]["retrieval"]["usd"], 0.2748476)
        self.assertEqual(results["window"]["full"]["usd"], 4.31191966)
        self.assertEqual(results["window"]["window"]["usd"], 8.8093987)
        self.assertEqual(results["shuttle"]["4000000"]["calls"], 20)
        self.assertEqual(results["battle03s"]["packet"]["calls"], 19)
        with self.assertRaises(ValueError):
            economics.summarize([dict(in_tok=10, cached_tok=11, out_tok=0)])

    def test_ratings_and_cited_turns(self):
        result = alert_review.review()
        self.assertEqual(result["counts"], {
            "full": dict(supported=14, uncertain=4, unsupported=2),
            "window": dict(supported=8, uncertain=7, unsupported=5),
        })
        claims = {r["turn"]: r for r in result["rows"]
                  if r["kind"] == "false_claim" and r["arm"] == "full"}
        examples = economics.load(economics.RECORDS / "excerpts.json")
        self.assertEqual(len(examples), 2)
        for example in examples:
            chain = example["chain"]
            events = {f"{chain}:{e['seq']}": e for e in example["events"]}
            claim = claims[f"{chain}:{example['claim']}"]
            self.assertEqual(claim["label"], "supported")
            self.assertIn(claim["quote"], events[claim["turn"]]["excerpt"].replace("`", ""))
            self.assertIn(claim["evidence"], events)
