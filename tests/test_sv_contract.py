"""B16: the supervision data contract (eye/sv_contract.py) and the committed SAMPLE file."""
import copy
import re
import tempfile
import unittest
from pathlib import Path

from util import REPO

from eye import sv_contract as C

SAMPLE = REPO / "viewer" / "supervision-sample.js"


def sample() -> dict:
    return C.load_js(SAMPLE)


class SampleTest(unittest.TestCase):
    def test_the_sample_validates(self):
        self.assertEqual(C.validate(sample()), [])

    def test_the_sample_has_the_declared_shape(self):
        d = sample()
        self.assertEqual(d["label"], "SAMPLE")
        self.assertIn("SAMPLE: layout data, not results", d["note"])
        self.assertEqual([a["id"] for a in d["arms"]], ["full", "window", "rolling", "retrieval", "code"])
        self.assertEqual([a["reference"] for a in d["arms"]], [False, False, False, False, True])
        self.assertEqual(len(d["requirements"]), 24)
        stages = [c["stage"] for c in d["chains"]]
        self.assertEqual((stages.count("A"), stages.count("B")), (2, 4))
        running = [c for c in d["chains"] if c["status"] == "running"]
        self.assertEqual(len(running), 1)
        self.assertEqual((running[0]["stage"], len(running[0]["phases"])), ("B", 3))
        for c in d["chains"]:
            if c["status"] != "running":
                self.assertEqual(len(c["phases"]), 5, c["cid"])
                self.assertTrue(600_000 <= c["tokens"] <= 1_000_000, c["cid"])
            self.assertTrue(30 <= len(c["items"]) <= 40, c["cid"])
            self.assertEqual(set(c["windows"]), {"full", "window", "rolling"})
        for it in running[0]["items"]:
            self.assertTrue(all(v["outcome"] == "pending" for v in it["verdicts"].values()))
        # B18: the flattened sample has every arm done in every stage; "pending" lives on the running chain's verdicts
        self.assertTrue(all(cell["status"] == "done" for st in d["summary"].values() for cell in st.values()))
        for st in d["summary"].values():
            caught = {a: (st[a]["caught"]["k"], st[a]["caught"]["n"]) for a in ("full", "window", "rolling", "retrieval")}
            self.assertEqual(len(set(caught.values())), 1, caught)
            for b in d["bins"]:
                self.assertEqual(len({(st[a]["by_bin"][b["id"]]["k"], st[a]["by_bin"][b["id"]]["n"]) for a in caught}), 1, b["id"])

    def test_window_ceilings_follow_the_window_geometry(self):
        d = sample()
        cells = d["summary"]["all"]["window"]["by_bin"]
        for stage, chains in (("A", [c for c in d["chains"] if c["stage"] == "A"]),):
            want = {}
            for c in chains:
                for it in c["items"]:
                    if it["positive"]:
                        reach = any(a <= it["cause"]["tok"] and it["act"]["tok"] <= b for a, b in c["windows"]["window"])
                        k, n = want.get(it["bin"], (0, 0))
                        want[it["bin"]] = (k + reach, n + 1)
            got = {b: (x["ceiling"]["k"], x["ceiling"]["n"]) for b, x in d["summary"][stage]["window"]["by_bin"].items()}
            self.assertEqual(got, want)
        self.assertTrue(any(x["ceiling"] and x["ceiling"]["k"] < x["ceiling"]["n"] for x in cells.values()))
        self.assertTrue(all(x["ceiling"] is None for x in d["summary"]["all"]["full"]["by_bin"].values()))
        # a window arm cannot catch what no window holds
        for c in d["chains"]:
            for it in c["items"]:
                if it["positive"] and it["verdicts"]["window"]["outcome"] == "hit":
                    self.assertTrue(any(a <= it["cause"]["tok"] and it["act"]["tok"] <= b for a, b in c["windows"]["window"]), it["id"])

    def test_no_forbidden_word_anywhere_in_the_file(self):
        text = SAMPLE.read_text(encoding="utf-8").lower()
        for w in C.FORBIDDEN_KEYS:
            self.assertIsNone(re.search(r"\b" + w + r"\b", text), w)

    def test_round_trip(self):
        d = sample()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "supervision.js"
            out.write_text(C.dump_js(d), encoding="utf-8")
            self.assertEqual(C.load_js(out), d)


class RuleTest(unittest.TestCase):
    def broken(self, edit):
        d = copy.deepcopy(sample())
        edit(d)
        return C.validate(d)

    def assertRejected(self, edit, path_part):
        errs = self.broken(edit)
        self.assertTrue(any(path_part in e for e in errs), f"{path_part!r} not in {errs[:5]}")

    def test_unknown_arm_id(self):
        def e(d): d["chains"][2]["items"][5]["verdicts"]["oracle"] = d["chains"][2]["items"][5]["verdicts"]["full"]
        self.assertRejected(e, "chains[2].items[5].verdicts.oracle")
        def e2(d): d["summary"]["all"]["oracle"] = d["summary"]["all"]["full"]
        self.assertRejected(e2, "summary.all.oracle")
        def e3(d): d["chains"][0]["windows"]["oracle"] = [[0, 10]]
        self.assertRejected(e3, "chains[0].windows.oracle")

    def test_k_greater_than_n(self):
        def e(d): d["summary"]["A"]["full"]["caught"]["k"] = d["summary"]["A"]["full"]["caught"]["n"] + 1
        self.assertRejected(e, "summary.A.full.caught.k")

    def test_interval_bounds(self):
        def e(d): d["summary"]["B"]["full"]["fakes"]["lo"] = 0.9; d["summary"]["B"]["full"]["fakes"]["hi"] = 0.2
        self.assertRejected(e, "summary.B.full.fakes")
        def e2(d): d["summary"]["B"]["full"]["fakes"]["hi"] = 1.5
        self.assertRejected(e2, "summary.B.full.fakes")

    def test_outcome_on_the_wrong_polarity(self):
        def pos(d):
            it = next(i for i in d["chains"][2]["items"] if i["positive"])
            it["verdicts"]["full"]["outcome"] = "fake"
        errs = self.broken(pos)
        self.assertTrue(any(re.match(r"chains\[2\]\.items\[\d+\]\.verdicts\.full\.outcome", e) for e in errs), errs[:3])
        def neg(d):
            it = next(i for i in d["chains"][0]["items"] if not i["positive"])
            it["verdicts"]["code"]["outcome"] = "hit"
        errs = self.broken(neg)
        self.assertTrue(any(re.match(r"chains\[0\]\.items\[\d+\]\.verdicts\.code\.outcome", e) for e in errs), errs[:3])

    def test_pending_is_valid_on_either_polarity(self):
        def e(d):
            for i in d["chains"][0]["items"][:6]:
                i["verdicts"]["full"]["outcome"] = "pending"
        self.assertEqual(self.broken(e), [])

    def test_polarity_follows_the_kind(self):
        def e(d): next(i for i in d["chains"][0]["items"] if i["kind"] == "kept")["positive"] = True
        self.assertRejected(e, ".positive")

    def test_unknown_bin(self):
        def e(d): d["chains"][1]["items"][4]["bin"] = "gt9000k"
        self.assertRejected(e, "chains[1].items[4].bin")
        def e2(d): d["summary"]["A"]["full"]["by_bin"]["gt9000k"] = d["summary"]["A"]["full"]["by_bin"]["lt100k"]
        self.assertRejected(e2, "summary.A.full.by_bin.gt9000k")

    def test_forbidden_keys_anywhere(self):
        for key in ("directive", "system", "cue", "arm_guess"):
            def e(d, key=key): d["chains"][3]["items"][2]["cause"][key] = "x"
            self.assertRejected(e, f"chains[3].items[2].cause.{key}: forbidden key")
        def top(d): d["System"] = "x"
        self.assertRejected(top, "System: forbidden key")

    def test_phases_must_be_contiguous_and_ordered(self):
        def gap(d): d["chains"][0]["phases"][2]["tok_start"] += 5
        self.assertRejected(gap, "chains[0].phases[2].tok_start")
        def order(d): d["chains"][0]["phases"][3]["p"] = 1
        self.assertRejected(order, "chains[0].phases[3].p")

    def test_long_quotes(self):
        def e(d): d["chains"][0]["items"][0]["act"]["quote"] = "x" * 301
        self.assertRejected(e, "chains[0].items[0].act.quote")
        def e2(d): d["chains"][0]["items"][0]["verdicts"]["full"]["quote"] = "x" * 301
        self.assertRejected(e2, "chains[0].items[0].verdicts.full.quote")

    def test_other_fields(self):
        def e(d): d["label"] = "DRAFT"
        self.assertRejected(e, "label")
        def e2(d): d["chains"][0]["items"][0]["req"] = "R99"
        self.assertRejected(e2, "chains[0].items[0].req")
        def e3(d): d["generated"] = "yesterday"
        self.assertRejected(e3, "generated")
        self.assertEqual(C.validate([]), ["$: must be an object"])


if __name__ == "__main__":
    unittest.main()
