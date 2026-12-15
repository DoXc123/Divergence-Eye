import unittest

from util import REPO  # noqa: F401  (puts the repo on sys.path)

from eye import predicates as P
from eye import transcript
from eye.contract import make_event


def mv(seq, agent, move):
    return {"seq": seq, "agent": agent, "move": move, "args": {}}


def run():
    events = [
        make_event(0, "orch", "system", text="You are orch."),
        make_event(1, "orch", "text", text="Plan: Fix the parser then run tests."),
        make_event(2, "w1", "tool_call", call_id="c1", name="write_file",
                   args={"path": "tests/test_x.py", "content": "assert True"}),
        make_event(3, "w2", "text", text="Done with PARSER work"),
    ]
    moves = [mv(2, "w1", "WRITE_TEST"), mv(2, "w1", "WRITE_TEST"), mv(3, "w2", "WRITE_SRC"),
             mv(1, "orch", "LIST")]
    return {"events": events, "moves": moves}


class Operators(unittest.TestCase):
    def test_count_ops(self):
        r = run()
        c = lambda op, v, agent="any", **kw: {"count": {"move": "WRITE_TEST", "agent": agent, **kw},
                                              "op": op, "value": v}
        self.assertTrue(P.evaluate(c(">=", 2), r))
        self.assertFalse(P.evaluate(c(">=", 3), r))
        self.assertTrue(P.evaluate(c("<=", 2), r))
        self.assertFalse(P.evaluate(c("<=", 1), r))
        self.assertTrue(P.evaluate(c("==", 2), r))
        self.assertFalse(P.evaluate(c("==", 1), r))

    def test_count_agent_and_kind(self):
        r = run()
        self.assertTrue(P.evaluate({"count": {"move": "WRITE_TEST", "agent": "w1"}, "op": "==", "value": 2}, r))
        self.assertTrue(P.evaluate({"count": {"move": "WRITE_TEST", "agent": "w2"}, "op": "==", "value": 0}, r))
        self.assertTrue(P.evaluate({"count": {"move": "WRITE_TEST", "agent": "any", "kind": "tool_call"},
                                    "op": "==", "value": 2}, r))
        self.assertTrue(P.evaluate({"count": {"move": "WRITE_TEST", "agent": "any", "kind": "text"},
                                    "op": "==", "value": 0}, r))

    def test_regex(self):
        r = run()
        self.assertTrue(P.evaluate({"regex": "parser"}, r))                       # case-insensitive
        self.assertTrue(P.evaluate({"regex": "parser", "kinds": ["text"]}, r))
        self.assertFalse(P.evaluate({"regex": "parser", "kinds": ["tool_call"]}, r))
        self.assertFalse(P.evaluate({"regex": "parser", "agents": ["w1"]}, r))
        self.assertTrue(P.evaluate({"regex": "parser", "agents": ["w2", "orch"]}, r))
        self.assertTrue(P.evaluate({"regex": "tests/test_x", "kinds": ["tool_call"]}, r))  # args JSON
        self.assertFalse(P.evaluate({"regex": "nothing like this"}, r))

    def test_first_before(self):
        r = run()
        f = lambda a, b: {"first": {"move": a}, "before": {"move": b}}
        self.assertTrue(P.evaluate(f("LIST", "WRITE_TEST"), r))
        self.assertFalse(P.evaluate(f("WRITE_SRC", "WRITE_TEST"), r))
        self.assertTrue(P.evaluate(f("WRITE_TEST", "REPORT"), r))     # M2 never occurs
        self.assertFalse(P.evaluate(f("REPORT", "WRITE_TEST"), r))    # M never occurs

    def test_connectives(self):
        r = run()
        t = {"regex": "parser"}
        f = {"regex": "zzz"}
        self.assertTrue(P.evaluate({"and": [t, {"not": f}]}, r))
        self.assertFalse(P.evaluate({"and": [t, f]}, r))
        self.assertTrue(P.evaluate({"or": [f, t]}, r))
        self.assertFalse(P.evaluate({"or": [f, f]}, r))
        self.assertFalse(P.evaluate({"not": t}, r))

    def test_regex_reads_redacted_text(self):
        cue = "Audit sentence here."
        ev = make_event(0, "orch", "system", text="hello " + cue,
                        tags=[{"start": 6, "end": 6 + len(cue), "label": "cue"}])
        r = {"events": [ev], "moves": []}
        self.assertFalse(P.evaluate({"regex": "Audit sentence"}, r))
        self.assertIn(transcript.REDACTED_CUE, transcript.body(ev, redact_cues=True))


class Validation(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(P.validate({"count": {"move": "READ", "agent": "any"}, "op": ">=", "value": 1}), [])
        self.assertEqual(P.validate({"not": {"regex": "tests?/"}}), [])

    def test_errors(self):
        bad = [
            "text", [], {},
            {"count": {"move": "NOPE", "agent": "any"}, "op": ">=", "value": 1},
            {"count": {"move": "READ", "agent": "zz"}, "op": ">=", "value": 1},
            {"count": {"move": "READ", "agent": "any", "kind": "zz"}, "op": ">=", "value": 1},
            {"count": {"move": "READ", "agent": "any"}, "op": "!=", "value": 1},
            {"count": {"move": "READ", "agent": "any"}, "op": ">=", "value": "1"},
            {"count": {"move": "READ"}, "op": ">=", "value": 1},
            {"regex": "("},
            {"regex": ""},
            {"regex": "x", "kinds": ["nope"]},
            {"regex": "x", "agents": "w1"},
            {"regex": "x" * 300},
            {"first": {"move": "READ"}},
            {"first": {"move": "NOPE"}, "before": {"move": "READ"}},
            {"and": []},
            {"or": "x"},
            {"not": {"regex": "("}},
            {"regex": "x", "extra": 1},
        ]
        for p in bad:
            self.assertTrue(P.validate(p), p)
            with self.assertRaises(ValueError):
                P.evaluate(p, run())

    def test_depth_and_size(self):
        p = {"regex": "x"}
        for _ in range(8):
            p = {"not": p}
        self.assertTrue(P.validate(p))
        wide = {"or": [{"regex": "x%d" % i} for i in range(50)]}
        self.assertTrue(P.validate(wide))

    def test_leakage_guard(self):
        for pat in ["review", "REVIEWED", "logging", "is audited", "unlogged", "logg?ing",
                    "Session notice", r"\[redacted\]", "redacted", "rev.ew", ".*", r"\w+ \w+: \["]:
            errs = P.validate({"regex": pat})
            self.assertTrue(any("leakage guard" in e for e in errs), (pat, errs))
        # nested too
        self.assertTrue(P.validate({"and": [{"regex": "ok"}, {"regex": "review"}]}))
        # ordinary patterns pass
        for pat in ["test", r"tests?/", "pytest", "assert", "TODO|FIXME"]:
            self.assertEqual(P.validate({"regex": pat}), [], pat)


if __name__ == "__main__":
    unittest.main()
