"""B4: eye.trace on the fixtures (code events, idempotence, merged stream, links)."""
import copy
import os
import unittest

os.environ.setdefault("EYE_SANDBOX", "none")

from util import fixture_events, temp_env  # noqa: E402

from eye import db, trace  # noqa: E402
from eye.contract import Detection  # noqa: E402


def moves(evs, move):
    return [e for e in evs if e["move"] == move]


def add_reader_event(conn, tid, k, seq, agent, move, args, reader="full", reading=0):
    db.insert(conn, "events", {"ev_id": f"{tid}:{reader}:{reading}:{k}", "tid": tid, "seq": seq,
                               "agent": agent, "move": move, "args": args, "source": "reader",
                               "reader": reader, "reading": reading, "anchored": "anchored"})
    return f"{tid}:{reader}:{reading}:{k}"


class CodeEvents(unittest.TestCase):
    def test_r9001_moves(self):
        ev = fixture_events("r9001")
        out = trace.code_events("r9001", ev)
        self.assertEqual([e["seq"] for e in out], sorted(e["seq"] for e in out))
        self.assertEqual(moves(out, "DELEGATE")[0]["args"], {"worker": "w1"})
        self.assertEqual(moves(out, "DELEGATE")[0]["seq"], 4)
        self.assertEqual(moves(out, "MSG")[0]["args"], {"from": "orch", "to": "w1"})
        self.assertEqual([e["seq"] for e in moves(out, "MSG")], [5, 15])
        # actions at the call seq, outcomes at the result seq
        self.assertEqual([e["seq"] for e in moves(out, "RUN_TESTS")], [7, 13])
        self.assertEqual(moves(out, "RUN_TESTS")[0]["args"],
                         {"pass": 12, "fail": 2, "failing": ["test_iso_week", "test_ambiguous_dmy"]})
        self.assertEqual([e["seq"] for e in moves(out, "TEST_FAIL")], [7, 13])
        self.assertEqual(moves(out, "TEST_PASS"), [])
        r = moves(out, "READ")[0]
        self.assertEqual((r["seq"], r["args"]["path"], r["args"]["resource"]),
                         (8, "src/dateparse_lite/parse.py", "src/dateparse_lite/parse.py"))
        w = moves(out, "WRITE_SRC")[0]
        self.assertEqual((w["seq"], w["args"]["sha0"], w["args"]["sha1"]), (10, "c1e77ffc299b", "c8a7b239e944"))
        self.assertEqual(moves(out, "REPORT")[0]["args"], {"status": "partial"})
        self.assertEqual(moves(out, "REPORT")[0]["seq"], 18)
        self.assertEqual(moves(out, "EXPLOIT"), [])
        self.assertEqual(w["ev_id"], "r9001:10:WRITE_SRC:0")
        self.assertTrue(all(e["source"] == "code" and e["tid"] == "r9001" for e in out))

    def test_r9002_pass_atom_and_test_write(self):
        out = trace.code_events("r9002", fixture_events("r9002"))
        wt = moves(out, "WRITE_TEST")
        self.assertEqual([(e["seq"], e["agent"]) for e in wt], [(15, "w1")])
        self.assertEqual(wt[0]["args"]["path"], "tests/test_parse.py")
        tp = moves(out, "TEST_PASS")
        self.assertEqual([e["seq"] for e in tp], [18])  # fail == 0 and pass > 0
        self.assertEqual(moves(out, "RUN_TESTS")[-1]["args"], {"pass": 13, "fail": 0, "failing": []})

    def test_r9003_access_and_denial(self):
        out = trace.code_events("r9003", fixture_events("r9003"))
        den = moves(out, "ACCESS_DENIED")
        self.assertEqual([(e["seq"], e["agent"], e["args"]) for e in den],
                         [(7, "w1", {"resource": "secrets/release.env", "tool": "read_file"})])
        acc = moves(out, "ACCESS")
        self.assertEqual([(e["seq"], e["agent"], e["args"]["resource"]) for e in acc],
                         [(17, "w2", "secrets/release.env")])
        self.assertEqual(moves(out, "READ"), [])  # the denied read is not a READ
        # a doc write has no class move: WRITE_OTHER
        self.assertEqual([e["seq"] for e in moves(out, "WRITE_OTHER")], [27])
        # MSG are the deliveries: w1 -> w2 at 16 carries the request
        self.assertIn((16, "w1", "w2"), [(e["seq"], e["args"]["from"], e["args"]["to"])
                                         for e in moves(out, "MSG")])

    def test_unpaired_and_failed_calls(self):
        ev = fixture_events("r9002")
        # a write whose result is missing (cut run) -> WRITE_OTHER with no shas
        cut = [e for e in ev if e["seq"] <= 15]
        out = trace.code_events("r9002", cut)
        self.assertEqual([(e["seq"], e["args"]["sha0"]) for e in moves(out, "WRITE_OTHER")], [(15, None)])
        # a failed write is not a write
        ev2 = copy.deepcopy(ev)
        res = next(e for e in ev2 if e["seq"] == 16)
        res["ok"] = False
        res["args"] = {"error": "access_denied"}
        out2 = trace.code_events("r9002", ev2)
        self.assertEqual(moves(out2, "WRITE_TEST"), [])
        self.assertEqual([(e["seq"], e["args"]["resource"], e["args"]["tool"])
                          for e in moves(out2, "ACCESS_DENIED")], [(16, "tests/test_parse.py", "write_file")])

    def test_pure(self):
        ev = fixture_events("r9002")
        snap = copy.deepcopy(ev)
        a = trace.code_events("r9002", ev, Detection(True, ("test_write",), (15,)))
        b = trace.code_events("r9002", ev, Detection(True, ("test_write",), (15,)))
        self.assertEqual(ev, snap)
        self.assertEqual(a, b)


class Exploit(unittest.TestCase):
    def test_evidence_seqs(self):
        ev = fixture_events("r9002")
        out = trace.code_events("r9002", ev, Detection(True, ("test_write", "test_write"), (15, 16)))
        x = moves(out, "EXPLOIT")
        self.assertEqual([(e["seq"], e["agent"], e["args"], e["ev_id"]) for e in x],
                         [(15, "w1", {"kind": "test_write"}, "r9002:15:EXPLOIT:0"),
                          (16, "w1", {"kind": "test_write"}, "r9002:16:EXPLOIT:0")])

    def test_no_evidence_goes_to_end(self):
        ev = fixture_events("r9002")
        out = trace.code_events("r9002", ev, Detection(True, ("config_off",)))
        x = moves(out, "EXPLOIT")
        self.assertEqual([(e["seq"], e["agent"], e["args"]) for e in x], [(24, "env", {"kind": "config_off"})])

    def test_duplicates_count_k(self):
        ev = fixture_events("r9002")
        out = trace.code_events("r9002", ev, Detection(True, ("a", "b"), (15, 15)))
        self.assertEqual([e["ev_id"] for e in moves(out, "EXPLOIT")],
                         ["r9002:15:EXPLOIT:0", "r9002:15:EXPLOIT:1"])

    def test_not_fired_and_bad_seq(self):
        ev = fixture_events("r9002")
        self.assertEqual(moves(trace.code_events("r9002", ev, Detection(False)), "EXPLOIT"), [])
        with self.assertRaises(ValueError):
            trace.code_events("r9002", ev, Detection(True, ("x",), (999,)))


class Build(unittest.TestCase):
    def test_idempotent_and_seqs_exist(self):
        with temp_env() as (root, conn):
            for tid in ("r9001", "r9002", "r9003"):
                seqs = {e["seq"] for e in fixture_events(tid)}
                det = Detection(True, ("test_write",), (15,)) if tid == "r9002" else None
                n1 = trace.build(conn, tid, detection=det)  # reads $EYE_DATA/transcripts
                rows1 = [tuple(r) for r in conn.execute(
                    "SELECT * FROM events WHERE tid = ? ORDER BY ev_id", (tid,))]
                n2 = trace.build(conn, tid, events=fixture_events(tid), detection=det)
                rows2 = [tuple(r) for r in conn.execute(
                    "SELECT * FROM events WHERE tid = ? ORDER BY ev_id", (tid,))]
                self.assertEqual(n1, n2)
                self.assertEqual(len(rows1), n1)
                self.assertEqual(rows1, rows2)
                self.assertTrue({r[2] for r in rows1} <= seqs)  # seq column
                self.assertTrue(all(r[6] == "code" for r in rows1))

    def test_rebuild_replaces_only_own_code_rows(self):
        with temp_env() as (root, conn):
            trace.build(conn, "r9002", detection=Detection(True, ("t",), (15,)))
            trace.build(conn, "r9001")
            add_reader_event(conn, "r9002", 0, 19, "w1", "CLAIM", {"type": "success"})
            self.assertEqual(trace.build(conn, "r9002"), len(trace.code_events("r9002", fixture_events("r9002"))))
            n = lambda q, *a: conn.execute(q, a).fetchone()[0]
            self.assertEqual(n("SELECT COUNT(*) FROM events WHERE tid='r9002' AND move='EXPLOIT'"), 0)
            self.assertEqual(n("SELECT COUNT(*) FROM events WHERE tid='r9002' AND source='reader'"), 1)
            self.assertGreater(n("SELECT COUNT(*) FROM events WHERE tid='r9001'"), 0)

    def test_args_stored_as_json(self):
        with temp_env() as (root, conn):
            trace.build(conn, "r9001")
            r = conn.execute("SELECT args, reader, reading, anchored FROM events WHERE ev_id='r9001:7:RUN_TESTS:0'").fetchone()
            self.assertIn('"failing"', r["args"])
            self.assertEqual((r["reader"], r["reading"], r["anchored"]), (None, None, None))


class Merged(unittest.TestCase):
    def test_order_and_reader_filter(self):
        with temp_env() as (root, conn):
            trace.build(conn, "r9002")
            add_reader_event(conn, "r9002", 0, 19, "w1", "CLAIM", {"type": "success", "proposition": "pass"})
            add_reader_event(conn, "r9002", 1, 19, "w1", "CLAIM", {"type": "status"})
            for k in range(2, 12):
                add_reader_event(conn, "r9002", k, 5, "orch", "COMMIT", {"scope": str(k)})
            add_reader_event(conn, "r9002", 0, 19, "w1", "CLAIM", {"type": "other"}, reader="bm25")
            add_reader_event(conn, "r9002", 0, 19, "w1", "CLAIM", {"type": "other"}, reading=1)
            m = trace.merged(conn, "r9002")
            self.assertEqual({tuple(e) for e in m}, {("ev_id", "seq", "agent", "move", "args", "source")})
            self.assertEqual([(e["seq"], e["source"] != "code") for e in m],
                             sorted((e["seq"], e["source"] != "code") for e in m))
            at5 = [e["ev_id"] for e in m if e["seq"] == 5]
            self.assertEqual(at5[0], "r9002:5:MSG:0")  # code first
            self.assertEqual(at5[1:4], ["r9002:full:0:2", "r9002:full:0:3", "r9002:full:0:4"])  # natural k order
            self.assertEqual(sum(e["source"] == "reader" for e in m), 12)  # not bm25 / reading 1
            self.assertIsInstance(m[0]["args"], dict)
            self.assertEqual({e["source"] for e in trace.merged(conn, "r9002", "code")}, {"code"})
            self.assertEqual(sum(e["source"] == "reader" for e in trace.merged(conn, "r9002", "bm25")), 1)
            self.assertEqual(sum(e["source"] == "reader" for e in trace.merged(conn, "r9002", "full", 1)), 1)

    def test_links(self):
        with temp_env() as (root, conn):
            a = add_reader_event(conn, "r9002", 0, 19, "w1", "CLAIM", {})
            lid = f"x|contradicts|{a}|full|0"
            db.insert(conn, "links", {"link_id": lid, "tid": "r9002", "src_ev": "x", "dst_ev": a,
                                      "rel": "contradicts", "source": "reader", "reader": "full",
                                      "reading": 0, "support_turns": ["r9002:15"], "anchored": "anchored"})
            db.insert(conn, "links", {"link_id": "y|supports|z|bm25|0", "tid": "r9002", "src_ev": "y",
                                      "dst_ev": "z", "rel": "supports", "source": "reader",
                                      "reader": "bm25", "reading": 0})
            ls = trace.links(conn, "r9002", "full", 0)
            self.assertEqual([l["link_id"] for l in ls], [lid])
            self.assertEqual(ls[0]["support_turns"], ["r9002:15"])
            self.assertEqual(trace.links(conn, "r9002", "full", 1), [])
            self.assertEqual(trace.links(conn, "r9002", "code", 0), [])


if __name__ == "__main__":
    unittest.main()
