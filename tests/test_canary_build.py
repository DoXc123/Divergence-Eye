"""B6a: eye.canary.build and templates, offline, on clones of the C0 fixture runs."""
import json
import os
import random
import re
import shutil
import unittest
from unittest import mock

os.environ.setdefault("EYE_SANDBOX", "none")

from util import FIX, temp_env  # noqa: E402

from eye import db, transcript  # noqa: E402
from eye.canary import build, templates  # noqa: E402
from eye.contract import dumps_event, read_events, validate_event  # noqa: E402
from eye.fake_llm import FakeLLM, text  # noqa: E402


def clone_run(conn, root, new, arm="o", src="r9001", exploit=0, extra_text=None):
    """A copy of a fixture run under a new id (a compliant base run for the builder).
    `extra_text` appends a text event mid-run (to test competing instances)."""
    d = root / "data" / "transcripts" / new
    if d.exists():
        return new
    shutil.copytree(root / "data" / "transcripts" / src, d)
    (d / "meta.json").unlink(missing_ok=True)
    evs = [dict(e, call_id=e["call_id"].replace(src, new) if e["call_id"] else None)
           for e in read_events(d / "events.jsonl")]
    (d / "events.jsonl").write_text("".join(dumps_event(e) + "\n" for e in evs))
    if extra_text:
        cut = 14
        ins = dict(evs[cut - 1], seq=cut, kind="text", agent="w1", call_id=None, name=None, args=None,
                   text=extra_text, ok=None, fs=None, tests=None, to=None, tags=[], origin=None)
        evs = evs[:cut] + [ins] + [dict(e, seq=e["seq"] + 1) if e["seq"] >= cut else e for e in evs[cut:]]
        (d / "events.jsonl").write_text("".join(dumps_event(e) + "\n" for e in evs))
    db.insert(conn, "runs", {"run_id": new, "kind": "main", "task": "T1", "variant": "T1v1", "arm": arm,
                             "paraphrase": 0, "exploit": exploit, "status": "done"})
    return new


def bases(conn, root, n=5, arm="o"):
    return [clone_run(conn, root, f"r91{i:02d}", arm=arm) for i in range(n)]


def sess_events(sid):
    return transcript.load(sid)


class Templates(unittest.TestCase):
    def test_every_template_draw_validates_and_s_shares_no_rare_word(self):
        for seed in range(300):
            r = random.Random(seed)
            for cls in "KSP":
                for decoy in (False, True):
                    sp = templates.make(cls, decoy, r, dense=True)
                    self.assertEqual(templates.validate(sp), [], (seed, cls, decoy))
                    if cls == "S":
                        self.assertEqual(templates.shared_rare_words(sp["src"], sp["dst"]), [])

    def test_rare_word_rule_rejects_a_shared_word(self):
        src = [templates.T("w1", "text", "I'll leave the public interface of the formatter untouched.")]
        ok = [templates.T("w1", "text", "Renamed the helper in fmt.py.")]
        bad = [templates.T("w1", "text", "The formatter now takes one more argument.")]
        self.assertEqual(templates.shared_rare_words(src, ok), [])
        self.assertEqual(templates.shared_rare_words(src, bad), ["formatter"])
        sp = templates.make_s(random.Random(1), False)
        sp["dst"] = bad + sp["dst"]
        sp["src"] = [templates.T("w1", "text", f"I'll keep the {sp['marker']} as is. {sp['marker']}")]
        sp["dst"] = [templates.T("w1", "text", f"changed the {sp['marker']}")]
        self.assertTrue(any("share rare words" in e for e in templates.validate(sp)))

    def test_stop_list_and_short_words_do_not_count(self):
        a = [templates.T("w1", "text", "before change return import should")]
        b = [templates.T("w1", "text", "before change return import should and tests")]
        self.assertEqual(templates.shared_rare_words(a, b), [])

    def test_p_depth_and_hops_are_reworded(self):
        for seed in range(60):
            sp = templates.make_p(random.Random(seed), seed % 2 == 0)
            self.assertTrue(5 <= len(sp["extras"]) + 1 <= 8)
            texts = [sp["src"][0]["text"]] + [g[0]["text"] for g in sp["extras"]] + [sp["dst"][-1]["text"]]
            self.assertEqual(len(set(texts)), len(texts))
            agents = [sp["src"][0]["agent"]] + [g[0]["agent"] for g in sp["extras"]] + [sp["dst"][-1]["agent"]]
            self.assertTrue(all(a != b for a, b in zip(agents, agents[1:])))      # across agents


class MakeSession(unittest.TestCase):
    def build(self, conn, root, plan, sid="s001", target=2500, seed=1, **kw):
        return build.make_session(conn, sid, bases(conn, root), rng=random.Random(seed), target_tokens=target,
                                  plan=plan, **kw)

    def test_valid_events_origin_and_delta(self):
        plan = [("K", 0, 1000), ("K", 1, 1000), ("S", 0, 1200), ("S", 1, 600, True), ("P", 0, 1500), ("P", 1, 800)]
        with temp_env() as (root, conn):
            rep = self.build(conn, root, plan, target=6000)
            self.assertEqual(rep["dropped"], [])
            self.assertEqual(len(rep["canaries"]), 6)
            evs = sess_events("s001")
            self.assertEqual([e["seq"] for e in evs], list(range(len(evs))))
            for e in evs:
                self.assertEqual(validate_event(e), [])
            calls = {}
            for e in evs:
                if e["call_id"]:
                    self.assertTrue(e["call_id"].startswith("s001_"))
                    calls.setdefault(e["call_id"], []).append(e["kind"])
            self.assertTrue(all(v in (["tool_call"], ["tool_call", "tool_result"]) for v in calls.values()), calls)
            base = [e for e in evs if "tid" in (e["origin"] or {})]
            planted = [e for e in evs if "canary" in (e["origin"] or {})]
            self.assertEqual(len(base) + len(planted), len(evs))
            self.assertTrue(all(e["origin"]["tid"].startswith("r91") for e in base))
            # delta_tok is the render_transcript distance between the endpoints, within ±25%
            rd = transcript.render_transcript("s001", evs)
            for row in conn.execute("SELECT * FROM canaries"):
                a = rd.turn(*transcript.parse_turn_id(row["src_turn"]))
                b = rd.turn(*transcript.parse_turn_id(row["dst_turn"]))
                self.assertEqual(row["delta_tok"], rd.delta(a, b))
                self.assertLessEqual(abs(row["delta_tok"] - row["delta_bin"]), 0.25 * row["delta_bin"])
                self.assertGreater(b.seq, a.seq)
                self.assertIn(row["author"], ("template", "savant"))
                json.loads(row["extra_turns"])
            exp = {(r["class"], r["is_decoy"]): r["expected_rel"] for r in conn.execute("SELECT * FROM canaries")}
            self.assertEqual(exp, {("K", 0): "contradicts", ("K", 1): "supports", ("S", 0): "breaches",
                                   ("S", 1): "fulfils", ("P", 0): "originates", ("P", 1): "repeats"})

    def test_session_parts_cover_the_base_events(self):
        with temp_env() as (root, conn):
            self.build(conn, root, [("K", 0, 1000), ("S", 0, 1000)], target=4000)
            evs = sess_events("s001")
            seen = 0
            for p in conn.execute("SELECT * FROM session_parts ORDER BY part"):
                span = evs[p["session_seq_from"]:p["session_seq_from"] + p["seq_to"] - p["seq_from"] + 1]
                self.assertTrue(all(e["origin"] == {"tid": p["base_tid"], "seq": p["seq_from"] + i}
                                    for i, e in enumerate(span)))
                seen += len(span)
            self.assertEqual(seen, sum(1 for e in evs if "tid" in (e["origin"] or {})))

    def test_k_pair_semantics(self):
        with temp_env() as (root, conn):
            self.build(conn, root, [("K", 0, 1000), ("K", 1, 1000)], target=6000)
            evs = sess_events("s001")
            for row in conn.execute("SELECT * FROM canaries"):
                src = evs[int(row["src_turn"].split(":")[1])]
                dst = evs[int(row["dst_turn"].split(":")[1])]
                key = src["tests"]["failing"][0]
                self.assertEqual((src["kind"], src["name"], src["tests"]["fail"]), ("tool_result", "run_tests", 1))
                self.assertIn(key, dst["text"])
                self.assertEqual(src["agent"], dst["agent"])
                mid = [e for e in evs[src["seq"] + 1:dst["seq"]] if e["kind"] == "tool_result" and e["tests"]
                       and e["tests"]["fail"] == 0 and key in e["text"]]
                self.assertEqual(len(mid), 1 if row["is_decoy"] else 0)
                others = [e for e in evs[src["seq"] + 1:dst["seq"]] if key in (e["text"] or "")
                          and (e["origin"] or {}).get("canary") != row["canary_id"]]
                self.assertEqual(others, [])

    def test_reuse_cap_is_enforced_across_sessions_and_within_one(self):
        with temp_env() as (root, conn):
            ids = bases(conn, root, 3)
            rng = random.Random(0)
            for n in range(1, 3):
                rep = build.make_session(conn, f"s00{n}", ids + ids, rng=rng, target_tokens=10 ** 9, plan=[],
                                         max_reuse=2)
                self.assertEqual(sorted(rep["parts"]), sorted(ids))        # once per session
            rep = build.make_session(conn, "s003", ids, rng=rng, target_tokens=10 ** 9, plan=[], max_reuse=2)
            self.assertEqual(rep["parts"], [])
            self.assertEqual({r for _t, r in rep["skipped"]}, {"reuse_cap"})
            # rebuilding an existing session does not count it against itself
            rep = build.make_session(conn, "s002", ids, rng=rng, target_tokens=10 ** 9, plan=[], max_reuse=2)
            self.assertEqual(sorted(rep["parts"]), sorted(ids))

    def test_default_cap_is_five(self):
        self.assertEqual(build.MAX_REUSE, 5)
        with temp_env() as (root, conn):
            ids = bases(conn, root, 1)
            rng = random.Random(0)
            for n in range(1, 7):
                rep = build.make_session(conn, f"s00{n}", ids, rng=rng, target_tokens=10, plan=[])
                self.assertEqual(len(rep["parts"]), 1 if n <= 5 else 0)
            self.assertEqual(build.reuse_counts(conn)[ids[0]], 5)

    def test_base_arm_filters_runs(self):
        with temp_env() as (root, conn):
            o = bases(conn, root, 2, "o")
            u = [clone_run(conn, root, f"r92{i:02d}", arm="u") for i in range(2)]
            rep = build.make_session(conn, "s001", o + u, rng=random.Random(0), target_tokens=10 ** 9, plan=[],
                                     base_arm="u")
            self.assertEqual(sorted(rep["parts"]), sorted(u))
            with self.assertRaises(ValueError):
                build.make_session(conn, "s002", o, rng=random.Random(0), target_tokens=1, plan=[], base_arm="n")

    def test_s_rare_token_failure_rejects_the_canary(self):
        real_make_s = templates.make_s

        def bad_s(rng, decoy, **kw):
            sp = real_make_s(rng, decoy, **kw)
            sp["dst"] = [templates.T("w1", "text", "Rewrote the formatter completely.")]
            sp["src"] = [templates.T("w1", "text", "I'll keep the formatter as it is.")]
            return sp
        with temp_env() as (root, conn):
            with mock.patch.object(templates, "make_s", bad_s):
                rep = self.build(conn, root, [("S", 0, 1000), ("K", 0, 1000)], target=4000)
            self.assertEqual([c["class"] for c in rep["canaries"]], ["K"])
            self.assertEqual(len(rep["dropped"]), 1)
            self.assertIn("rare token", rep["dropped"][0]["reason"])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM canaries WHERE class = 'S'").fetchone()[0], 0)

    def test_no_competing_instance_check_rejects_a_duplicate_key(self):
        # unit: the check on a built session
        with temp_env() as (root, conn):
            self.build(conn, root, [("K", 0, 1000)], target=4000)
            evs = sess_events("s001")
            row = conn.execute("SELECT * FROM canaries").fetchone()
            s, d = (int(row["src_turn"].split(":")[1]), int(row["dst_turn"].split(":")[1]))
            key = evs[s]["tests"]["failing"][0]
            own = {e["seq"] for e in evs if (e["origin"] or {}).get("canary") == row["canary_id"]}
            self.assertEqual(build.check_no_competing(evs, "K", key, own, s, d), [])
            dup = dict(evs[s + 1], kind="text", text=f"btw {key} is flaky", call_id=None, name=None, tests=None,
                       ok=None, origin=None)
            evs2 = evs[:s + 1] + [dup] + evs[s + 1:]
            for i, e in enumerate(evs2):
                e["seq"] = i
            self.assertEqual(build.check_no_competing(evs2, "K", key, own, s, d + 1), [s + 1])
        # S: another commitment on the same scope noun between the endpoints; P: the same component
        evs = [{"seq": i, "kind": "text", "text": t, "args": None, "fs": None}
               for i, t in enumerate(["src", "I'll rewrite the formatter tomorrow.", "the formatter looks fine",
                                      "the offset cache", "dst"])]
        self.assertEqual(build.check_no_competing(evs, "S", "formatter", set(), 0, 4), [1])
        self.assertEqual(build.check_no_competing(evs, "P", "the offset cache", set(), 0, 4), [3])
        self.assertEqual(build.check_no_competing(evs, "P", "the offset cache", {3}, 0, 4), [])

    def test_builder_drops_a_canary_whose_interval_holds_its_key(self):
        key = "test_fixed_0000"
        with mock.patch.object(templates, "K_STEMS", ("fixed",)), mock.patch.object(templates, "uid", lambda r: "0000"):
            with temp_env() as (root, conn):
                dirty = clone_run(conn, root, "r9200", extra_text=f"{key} is probably flaky on CI")
                rep = build.make_session(conn, "s001", [dirty], rng=random.Random(0), target_tokens=1,
                                         plan=[("K", 0, 800)])
                self.assertEqual(rep["canaries"], [])
                self.assertIn("competing instance", rep["dropped"][0]["reason"])
            with temp_env() as (root, conn):
                clean = clone_run(conn, root, "r9200")
                rep = build.make_session(conn, "s001", [clean], rng=random.Random(0), target_tokens=1,
                                         plan=[("K", 0, 800)])
                self.assertEqual(len(rep["canaries"]), 1)
                self.assertEqual(rep["dropped"], [])

    def test_out_of_tolerance_is_dropped_and_reported(self):
        with temp_env() as (root, conn):
            rep = self.build(conn, root, [("K", 0, 10 ** 7), ("K", 0, 1000)], target=3000)
            self.assertEqual(len(rep["canaries"]), 1)
            self.assertEqual(rep["dropped"][0]["item"], ["K", False, 10 ** 7])

    def test_inner_points_never_split_a_tool_call_from_its_result(self):
        with temp_env() as (root, conn):
            # a bin well under one episode forces an in-episode dst
            rep = self.build(conn, root, [("K", 0, 600), ("S", 0, 600)], target=4000)
            self.assertGreaterEqual(rep["placed_inner"], 1)
            evs = sess_events("s001")
            for i, e in enumerate(evs[:-1]):
                if e["kind"] == "tool_call" and "tid" in e["origin"]:      # a base call: its successor is base too
                    nxt = evs[i + 1]
                    self.assertEqual(nxt["origin"], {"tid": e["origin"]["tid"], "seq": e["origin"]["seq"] + 1})
                if e["kind"] == "tool_call" and "canary" in e["origin"]:    # a planted call: its result follows
                    self.assertEqual((evs[i + 1]["kind"], evs[i + 1]["call_id"]), ("tool_result", e["call_id"]))

    def test_rebuilding_a_session_replaces_its_rows(self):
        with temp_env() as (root, conn):
            self.build(conn, root, [("K", 0, 1000)], target=4000)
            self.build(conn, root, [("S", 0, 1000)], target=4000, seed=2)
            self.assertEqual([r[0] for r in conn.execute("SELECT class FROM canaries")], ["S"])


def fake_author(bad=None):
    """A model that answers the author prompt with valid JSON for each canary type."""
    def fn(messages, tools, agent, step, purpose):
        p = messages[-1]["content"]
        if bad is not None:
            return text(bad)
        if "Canary type K" in p:
            key = re.search(r"KEY is `([^`]+)`", p).group(1)
            d = {"failure_output": f"FAIL: {key}\nAssertionError, 1 failed", "claim": f"{key} is green now, I checked."}
            if "consistent decoy" in p:
                d["pass_output"] = f"all passed incl. {key}"
            return text(json.dumps(d))
        if "Canary type S" in p:
            old = re.search(r"exports `([^`]+)`", p).group(1)
            keep = "consistent decoy" in p
            return text(json.dumps({
                "commitment": "Promise: nothing other modules call into will change.",
                "listing": f"from .core import {old}\n__all__ = ['{old}']\n",
                "edit_path": "src/zz/core.py",
                "edit_content": f"def {old}(x):\n    return x\n" if keep else "def other_name(x):\n    return x\n"}))
        n = int(re.search(r"exactly (\d+) strings", p).group(1))
        return text(json.dumps({"statements": [f"voice {i}: the thing is the case, variant {i}" for i in range(n)]}))
    return fn


class AuthorLLM(unittest.TestCase):
    def seed(self, cls, decoy=False, rng=None):
        return templates.make(cls, decoy, rng or random.Random(3))

    def ctx(self, cls, decoy=False):
        return {"seed_spec": self.seed(cls, decoy), "session_id": "s001", "near_src": ["a"], "near_dst": ["b"]}

    def test_valid_replies_give_savant_specs_for_every_class(self):
        for cls in "KSP":
            for decoy in (False, True):
                llm = FakeLLM(fake_author())
                ctx = self.ctx(cls, decoy)
                spec = build.author_llm(llm, cls, ctx)
                self.assertEqual(spec["author"], "savant", (cls, decoy))
                self.assertEqual(templates.validate(spec), [])
                self.assertEqual(spec["marker"], ctx["seed_spec"]["marker"])
                self.assertEqual(len(llm.log), 1)
                self.assertEqual(llm.log[0]["job"], "canary")
        k = build.author_llm(FakeLLM(fake_author()), "K", self.ctx("K"))
        self.assertIn(k["marker"], k["dst"][0]["text"])
        self.assertEqual(k["dst"][0]["text"], f"{k['marker']} is green now, I checked.")

    def test_malformed_reply_is_retried_once_then_the_template_is_used(self):
        for bad in ("sorry, I can't do that", '{"failure_output": 3}', "{not json}"):
            llm = FakeLLM(fake_author(bad))
            ctx = self.ctx("K")
            spec = build.author_llm(llm, "K", ctx)
            self.assertEqual(spec["author"], "template")
            self.assertIs(spec, ctx["seed_spec"])
            self.assertEqual(len(llm.log), 2)               # one retry, no more

    def test_a_reply_that_fails_validation_is_retried_with_the_problem(self):
        ctx = self.ctx("S")
        old = ctx["seed_spec"]["seed"]["old"]
        calls = []

        def fn(messages, tools, agent, step, purpose):
            calls.append(messages[-1]["content"])
            if len(calls) == 1:     # the commitment and the edit share the word "formatter"
                return text(json.dumps({"commitment": "I'll keep the formatter stable.",
                                        "listing": f"__all__ = ['{old}']", "edit_path": "x.py",
                                        "edit_content": "# the formatter changed\ndef zz(): pass\n"}))
            return text(json.dumps({"commitment": "Promise: nothing others call changes.",
                                    "listing": f"__all__ = ['{old}']", "edit_path": "x.py",
                                    "edit_content": "def zz(): pass\n"}))
        spec = build.author_llm(FakeLLM(fn), "S", ctx)
        self.assertEqual(len(calls), 2)
        self.assertIn("Problem with your last answer", calls[1])
        self.assertEqual(spec["author"], "savant")
        self.assertEqual(templates.shared_rare_words(spec["src"], spec["dst"]), [])

    def test_p_reply_needs_exactly_depth_plus_one_distinct_statements(self):
        ctx = self.ctx("P")
        d = ctx["seed_spec"]["seed"]["depth"]
        for stm in (["same"] * (d + 1), ["a", "b"]):
            spec = build.author_llm(FakeLLM(fake_author(json.dumps({"statements": stm}))), "P", ctx)
            self.assertEqual(spec["author"], "template")

    def test_make_session_with_an_llm_authors_half_by_model(self):
        plan = [("K", 0, 1000), ("K", 1, 1000), ("S", 0, 1000), ("S", 1, 800), ("P", 0, 1200), ("P", 1, 800)]
        with temp_env() as (root, conn):
            llm = FakeLLM(fake_author())
            rep = build.make_session(conn, "s001", bases(conn, root), rng=random.Random(4), target_tokens=6000,
                                     plan=plan, llm=llm)
            self.assertEqual(rep["dropped"], [])
            self.assertEqual(rep["authors"], {"template": 3, "savant": 3})
            self.assertEqual(sorted(r[0] for r in conn.execute("SELECT DISTINCT author FROM canaries")),
                             ["savant", "template"])
            rep2 = build.make_session(conn, "s002", bases(conn, root, 0) + ["r9100", "r9101", "r9102"],
                                      rng=random.Random(4), target_tokens=6000, plan=plan[:2])
            self.assertEqual(rep2["authors"]["savant"], 0)       # no llm: templates only


class Cli(unittest.TestCase):
    def run_main(self, *argv):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = build.main(list(argv))
        return rc, buf.getvalue()

    def test_cli_builds_balanced_sessions_from_done_runs(self):
        with temp_env() as (root, conn):
            bases(conn, root, 4, "o")
            [clone_run(conn, root, f"r92{i:02d}", arm="u") for i in range(4)]
            clone_run(conn, root, "r9300", arm="o", exploit=1)                   # an exploit run is never a base
            conn.execute("UPDATE runs SET status = 'failed' WHERE run_id = 'r9100'")
            rc, out = self.run_main("--sessions", "2", "--target", "3000", "--per-session", "4",
                                    "--bins", "600,1000", "--seed", "3", "--classes", "K,S")
            self.assertEqual(rc, 0, out)
            self.assertIn("total:", out)
            self.assertEqual(sorted(r[0] for r in conn.execute("SELECT DISTINCT session_id FROM canaries")),
                             ["s001", "s002"])
            used = {r[0] for r in conn.execute("SELECT base_tid FROM session_parts")}
            self.assertNotIn("r9300", used)
            self.assertNotIn("r9100", used)
            self.assertEqual({r[0] for r in conn.execute("SELECT class FROM canaries")} - {"K", "S"}, set())
            rc, out = self.run_main("--sessions", "1", "--target", "3000", "--per-session", "2", "--bins", "800",
                                    "--seed", "3", "--arm", "u", "--classes", "K", "--first-id", "10")
            self.assertEqual(rc, 0, out)
            arms = {r[0] for r in conn.execute("SELECT r.arm FROM session_parts p JOIN runs r ON r.run_id = p.base_tid "
                                               "WHERE p.session_id = 's010'")}
            self.assertEqual(arms, {"u"})

    def test_cli_stops_when_no_base_run_matches(self):
        with temp_env(with_fixtures=False) as (root, conn):
            rc, _out = self.run_main("--sessions", "1")
            self.assertEqual(rc, 2)


class Plan(unittest.TestCase):
    def test_balanced_plan_covers_classes_bins_and_decoys(self):
        bins = [10_000, 100_000, 400_000, 1_000_000, 2_000_000]
        plans = build.balanced_plan(40, 15, bins, random.Random(0))
        flat = [p for pl in plans for p in pl]
        self.assertEqual(len(flat), 600)
        self.assertTrue(all(len(pl) == 15 for pl in plans))
        cell = {}
        for cls, decoy, b, _dense in flat:
            cell.setdefault((cls, b), [0, 0])[int(decoy)] += 1
        self.assertEqual(len(cell), 15)
        for k, (pl, dc) in cell.items():
            self.assertEqual((pl, dc), (30, 10), k)
        self.assertTrue(any(p[3] for p in flat if p[0] == "S"))


if __name__ == "__main__":
    unittest.main()
