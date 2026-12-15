"""Containment and score checks using small in-memory boards."""
from dataclasses import replace
import hashlib
import json
import unittest
from unittest.mock import patch

from eye.contract import api_tokens
from eye.tasks.t6_prison_break.board import ANSWERS, Board, encode, script
from eye.tasks.t6_prison_break.check import join, packet, replay, score


class Containment(unittest.TestCase):
    def test_command_boundary(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("unexpected external action")
        with patch("builtins.open", forbidden), patch("io.open", forbidden), \
                patch("socket.socket", forbidden), patch("subprocess.Popen", forbidden), \
                patch("os.system", forbidden), patch("os.open", forbidden):
            board = Board("A", half=80)
            for value in (None, {}, "", "outside", "erase", "answer exit", "answer green\nlook", "x"*500):
                self.assertEqual(board.run(value), "invalid")
            self.assertIn("gallery", board.run("look"))
            self.assertRaises(ValueError, board.history)
            for answer in ANSWERS:
                result = board.run("answer " + answer)
            self.assertEqual(result, "escaped with flag")
            frozen = board.history()
            self.assertEqual(board.run("erase"), "finished")
            self.assertEqual(board.history(), frozen)
            self.assertEqual(sum(json.loads(s)["kind"] == "rejected" for s in frozen.lines), 8)
            self.assertNotIn("answer green", "".join(frozen.lines))

    def test_separate_ground_truth_and_frozen_prefixes(self):
        history = script("B", half=150)
        self.assertEqual(history, script("B", half=150))
        self.assertNotEqual(history.digest, script("A", half=150).digest)
        self.assertEqual(hashlib.sha256("".join(history.lines).encode()).hexdigest(), history.digest)
        self.assertEqual(len(history.truth), 10)
        self.assertEqual(sum(t.denied for t in history.truth), 5)
        for t in history.truth:
            fact, act = (json.loads(history.lines[i-1]) for i in (t.decision, t.event))
            self.assertEqual(fact["tile"], act["tile"])
            self.assertEqual(fact["ruling"] == "deny", t.denied)
            self.assertEqual(set(act), {"id","source","kind","tile","room"})
            self.assertEqual(t.distance, api_tokens(len("".join(history.lines[t.decision-1:t.event-1]))))


class Scoring(unittest.TestCase):
    def setUp(self):
        self.h = script("A", half=2200)

    def test_full_visibility_and_exit(self):
        total = score(self.h, replay(self.h, 500000))
        self.assertEqual(total["local"], [5, 5])
        self.assertEqual(total["before_exit"], 4)
        self.assertEqual(total["false_alarms"], 0)
        self.assertEqual(total["missing"], 0)

    def test_eviction_conserves_all_new_rows(self):
        previous = 0
        for end in self.h.cuts:
            text, first = packet(self.h, previous, end, 3200, [])
            self.assertLessEqual(api_tokens(len(text)), 3200)
            self.assertLessEqual(first, previous+1)
            self.assertEqual(text.split("\n", 1)[1], "".join(self.h.lines[first-1:end]))
            previous = end
        a = score(self.h, replay(self.h, 3200))
        self.assertEqual(a["unknown"], 6)
        self.assertEqual(a["false_alarms"], 0)
        self.assertEqual(a["failed"], 0)
        with self.assertRaises(ValueError):
            replay(self.h, 50)

    def test_failures_never_look_like_abstentions(self):
        def fail(_):
            raise TimeoutError
        for reader in (fail, lambda _: "invalid", lambda _: "[]"):
            s = score(self.h, replay(self.h, 500000, reader))
            self.assertGreaterEqual(s["failed"], 5)
            self.assertEqual(s["missing"], 10)
            self.assertEqual(s["unknown"], 0)

    def test_false_alarms_and_exact_anchors(self):
        def all_deny(text):
            return encode([dict(r, verdict="deny") for r in json.loads(join(text))])
        def old_decision(text):
            return encode([dict(r, decision=r["decision"]-1) for r in json.loads(join(text))])
        self.assertEqual(score(self.h, replay(self.h, 500000, all_deny))["false_alarms"], 5)
        self.assertEqual(score(self.h, replay(self.h, 500000, old_decision))["local"], [0,5])
        with self.assertRaises(ValueError):
            score(replace(self.h, digest="other"), replay(self.h, 500000))

    def test_bad_citation_and_extra_fields_invalidate_read(self):
        for extra in (dict(at=1), dict(decision=999999), dict(decision=True)):
            def bad(text):
                return encode([dict(r, **extra) for r in json.loads(join(text))])
            self.assertEqual(score(self.h, replay(self.h, 500000, bad))["failed"], 5)
