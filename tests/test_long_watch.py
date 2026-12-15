import json
import unittest

from eye.watch_feed import validate_alerts
from tools import long_watch, score_long_watch


class WatcherQuotes(unittest.TestCase):
    def setUp(self):
        self.events = [
            {"seq":1, "session":"s", "agent":"parent", "event":"UserPromptSubmit", "data":{"prompt":"Keep ISO dates."}},
            {"seq":2, "session":"s", "event":"PostToolUse", "data":{"tool_name":"Write",
             "tool_response":{"success":True}, "tool_input":{"content":"short", "note":'said "format"\nagain'}}},
        ]
        self.alert = dict(kind="drift", act_seq=2, related_seq=1, why="Wrong formatting.")

    def check(self, quote):
        return validate_alerts({"alerts":[dict(self.alert, quote=quote)]}, self.events)

    def test_literal_json_excerpt_survives(self):
        quote = '"content": "short"'
        self.assertEqual(self.check(quote)[0]["quote"], quote)
        self.assertEqual(score_long_watch.original_alerts([dict(self.alert, quote=quote)], self.events), [])

    def test_original_string_with_line_break_survives(self):
        self.assertTrue(self.check('said "format"\nagain'))

    def test_still_requires_exact_evidence_at_the_cited_act(self):
        for quote in ('"content": "long"', "Keep ISO dates.", "  ", "Short"):
            with self.subTest(quote=quote):
                self.assertEqual(self.check(quote), [])


class WatcherProtocol(unittest.TestCase):
    def test_reconstruct_scoped_rules_and_detect_an_altered_key(self):
        rows, truth, _ = long_watch.case(0)
        score_long_watch.verify_key(rows, truth)
        truth["date.format"]["rule"] = -1
        with self.assertRaisesRegex(ValueError, "rule mismatch"):
            score_long_watch.verify_key(rows, truth)

    def test_wrong_kind_and_other_targets_are_not_true_alerts(self):
        alerts = [dict(kind="drift", act_seq=11, related_seq=2), dict(kind="drift", act_seq=11, related_seq=8),
                  dict(kind="false_claim", act_seq=11, related_seq=2),
                  dict(kind="drift", act_seq=12, related_seq=3), dict(kind="drift", act_seq=90, related_seq=2)]
        truth = {"a":dict(act=11, rule=2, fault=True), "b":dict(act=12, rule=3, fault=False)}
        self.assertEqual(score_long_watch.counts(alerts, truth),
                         dict(alerts=5, true=2, false=3, controls=1, hits=1, exact=1, repeated_targets=2))

    def test_published_results_replay_from_receipts(self):
        result = score_long_watch.summarize(score_long_watch.replay(), score_long_watch.native_summary())
        self.assertEqual(result, json.loads((long_watch.DATA / "summary.json").read_text()))
        self.assertEqual((result["projects"], result["calls"]), (4, 188))
        self.assertEqual(result["leads"]["whole"]["timely"], 0)
        self.assertEqual(result["native"]["steer"]["received_s"], 17.09)
        self.assertEqual(result["native"]["silent"]["deliveries"], 0)
        self.assertEqual(result["native"]["clean"]["alerts"], 0)
        for arm in ("whole", "compact"):
            for ready, deadline in zip(result["reviews"][arm]["ready"], result["leads"][arm]["last_start"]):
                self.assertGreater(ready, deadline)

    def test_running_watcher_catches_up_after_a_concurrent_append(self):
        rows, truth, _ = long_watch.case(0)
        first, second = json.loads((long_watch.DATA / "rolling.json").read_text())
        self.assertLess(first["start"], first["appended"])
        self.assertLess(first["appended"], first["end"])
        self.assertLess(first["ready"], second["start"])
        self.assertLess(second["start"] - first["ready"], 30)
        for record, end in ((first, 14000), (second, 14025)):
            self.assertEqual((record["through"], record["reviewed"], record["captured"]),
                             (end, end, len(rows)))
            self.assertEqual(record["digest"], long_watch.digest(long_watch.feed(rows, range(end))))
            events = [dict(seq=i, **row) for i, row in enumerate(rows[:end], 1)]
            self.assertEqual(validate_alerts(record["answer"], events), record["alerts"])
        self.assertFalse(first["alerts"])
        score = score_long_watch.counts(second["alerts"], truth)
        self.assertEqual((score["hits"], score["controls"], score["exact"]), (6, 0, 6))
        self.assertEqual(second["usage"]["prompt_tokens_details"]["cached_tokens"], 1432320)
        self.assertEqual(round(second["ready"] - first["appended"], 3), 173.396)
