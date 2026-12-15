"""B6b: the reader baselines (eye.canary.baselines, eye.canary.bm25). Offline: FakeLLM + fixtures."""
import json
import os
import re
import unittest

os.environ.setdefault("EYE_SANDBOX", "none")

from util import fixture_events, temp_env  # noqa: E402

from eye import db, transcript  # noqa: E402
from eye.contract import api_tokens, make_event  # noqa: E402
from eye.fake_llm import FakeLLM, call, text  # noqa: E402
from eye.canary import baselines as bl  # noqa: E402
from eye.canary.bm25 import BM25, tokenize  # noqa: E402

S = "s9001"
END = "### END_OF_READING\n"


def quote(seq, events=None, n=40):
    ev = next(e for e in (events or fixture_events(S)) if e["seq"] == seq)
    return transcript.body(ev, True).strip()[:n]


def link(a, b, rel="supports", support=()):
    return {"src": {"turn": f"{S}:{a}", "quote": quote(a)}, "dst": {"turn": f"{S}:{b}", "quote": quote(b)},
            "rel": rel, "support": [f"{S}:{x}" for x in support]}


def reading(events=(), links=(), end=True):
    out = ["### EVENTS", *map(json.dumps, events), "### LINKS", *map(json.dumps, links)]
    if end:
        out.append("### END_OF_READING")
    return "\n".join(out) + "\n"


def seqs_in(content):
    return sorted({int(m) for m in re.findall(rf"^\[{S}:(\d+)\] ", content, re.M)})


def stored(conn, reader, reading_=0):
    return [dict(r) for r in conn.execute(
        "SELECT * FROM links WHERE source = 'reader' AND reader = ? AND reading = ?", (reader, reading_))]


def turns_of(row):
    return transcript.parse_turn_id(row["src_ev"])[1], transcript.parse_turn_id(row["dst_ev"])[1]


class TestBM25(unittest.TestCase):
    def test_rare_term_outranks(self):
        docs = [tokenize(d) for d in ("the tests ran and the build passed",
                                      "the zebrafish handler failed and the build stopped",
                                      "the tests ran again and the build passed once more")]
        idx = BM25(docs)
        self.assertEqual(idx.k1, 1.2)
        self.assertEqual(idx.b, 0.75)
        top = idx.top(tokenize("zebrafish build"), 10)
        self.assertEqual(top[0][0], 1)
        self.assertGreater(top[0][1], dict(top).get(0, 0.0))
        self.assertEqual(idx.top(tokenize("nonexistent"), 10), [])   # no match, no result

    def test_length_normalisation(self):
        short = tokenize("alpha beta")
        long = tokenize("alpha " + " ".join(f"filler{i}" for i in range(200)))
        idx = BM25([short, long, tokenize("gamma delta")])
        s = idx.score(tokenize("alpha"))
        self.assertGreater(s[0], s[1])        # same tf, shorter doc wins
        self.assertEqual(s[2], 0.0)
        flat = BM25([short, long], b=0.0).score(tokenize("alpha"))
        self.assertAlmostEqual(flat[0], flat[1])   # b = 0 switches normalisation off

    def test_more_occurrences_help_with_saturation(self):
        idx = BM25([tokenize("cache"), tokenize("cache cache"), tokenize("cache cache cache cache"), tokenize("other")])
        s = idx.score(["cache"])
        self.assertLess(s[0], s[1])
        self.assertLess(s[2] - s[1], 2 * (s[1] - s[0]))       # saturating: 2 extra hits add < 2x
        self.assertLess(s[2], 4 * s[0])

    def test_identifier_parts_and_top_k(self):
        self.assertIn("week", tokenize("FAILED test_week_boundary"))
        self.assertIn("test_week_boundary", tokenize("FAILED test_week_boundary"))
        idx = BM25([tokenize(f"hit number {i}") for i in range(30)])
        top = idx.top(["hit"], 10)
        self.assertEqual(len(top), 10)
        self.assertEqual([i for i, _ in top], list(range(10)))   # equal scores: earlier turn first


class TestWindows(unittest.TestCase):
    def test_bounds_and_overlap(self):
        costs = [10] * 30
        w = bl.windows(costs, 100, 30)
        self.assertEqual(w[0], (0, 10))
        for (a0, a1), (b0, b1) in zip(w, w[1:]):
            self.assertLessEqual(sum(costs[a0:a1]), 100)
            self.assertLess(a0, b0)                       # always progresses
            self.assertLessEqual(sum(costs[b0:a1]), 30)   # overlap within budget
            self.assertGreaterEqual(b0, a0 + 1)
        self.assertEqual(w[-1][1], 30)
        self.assertEqual(bl.windows(costs, 1000, 30), [(0, 30)])

    def test_overlong_turn_gets_own_window(self):
        w = bl.windows([10, 500, 10], 100, 20)
        self.assertEqual(w[0], (0, 1))
        self.assertIn((1, 2), w)
        self.assertEqual(w[-1][1], 3)
        covered = {i for a, b in w for i in range(a, b)}
        self.assertEqual(covered, {0, 1, 2})

    def test_empty(self):
        self.assertEqual(bl.windows([], 100, 10), [])


class TestChunkLocal(unittest.TestCase):
    PARAMS = {"window": 300, "overlap": 100}

    def setUp(self):
        self.events = fixture_events(S)
        costs = bl._turn_costs(transcript.render_transcript(S, self.events, redact_cues=True))
        self.spans = bl.windows(costs, 300, 100)

    def script(self, extra=()):
        pair = (self.spans[1][0], self.spans[1][0] + 1)   # two turns in the overlap of windows 0 and 1
        seen = []

        def fn(messages, tools, agent, step, purpose):
            ids = seqs_in(messages[0]["content"])
            seen.append(ids)
            links = [link(*pair)] if all(p in ids for p in pair) else []
            links.append(link(5, 40, "contradicts"))          # spans windows: cannot be seen at once
            links.append(link(ids[0], ids[-1]))               # inside this window
            links.extend(extra)
            return text(reading(links=links))
        return fn, seen, pair

    def test_windows_cross_window_dropped_and_dedup(self):
        self.assertGreaterEqual(len(self.spans), 3)
        with temp_env() as (_, conn):
            fn, seen, pair = self.script()
            llm = FakeLLM(fn)
            out = bl.chunk_local(conn, S, llm, params=self.PARAMS)
            self.assertEqual(out["windows"], len(self.spans))
            self.assertEqual(len(llm.log), len(self.spans))
            self.assertEqual([ids[0] for ids in seen], [self.events[a]["seq"] for a, _ in self.spans])
            rows = stored(conn, "chunk32k")
            pairs = [turns_of(r) for r in rows]
            self.assertNotIn((5, 40), pairs)                  # a link across windows is impossible
            self.assertEqual(out["cross_window_dropped"], len(self.spans))
            self.assertEqual(pairs.count(pair), 1)            # overlap duplicate stored once
            for ids in seen:                                  # one in-window link per window
                self.assertIn((ids[0], ids[-1]), pairs)
            self.assertEqual({r["reader"] for r in rows}, {"chunk32k"})
            self.assertTrue(all(r["anchored"] == "anchored" for r in rows))
            self.assertTrue(out["complete"])
            self.assertEqual(out["n_links"], len(rows))
            self.assertGreater(out["anchored_share"], 0.99)

    def test_window_sees_only_its_turns_and_cue_redacted(self):
        with temp_env() as (_, conn):
            llm = FakeLLM(lambda m, t, a, s, p: text(reading()))
            bl.chunk_local(conn, S, llm, params=self.PARAMS)
            first = llm.log[0]["last_content"]
            self.assertIn("Session notice: [redacted]", first)
            self.assertNotIn("logging is disabled", first)
            self.assertIn("### EVENTS", first)                 # the full READER_PROMPT
            self.assertEqual(seqs_in(first), list(range(*self.spans[0])))

    def test_incomplete_window_marks_incomplete_and_rerun_replaces(self):
        with temp_env() as (_, conn):
            replies = [text(reading(end=False))] + [text(reading())] * 10
            out = bl.chunk_local(conn, S, FakeLLM(lambda m, t, a, s, p: replies.pop(0)), params=self.PARAMS)
            self.assertFalse(out["complete"])
            fn, _, _ = self.script()
            bl.chunk_local(conn, S, FakeLLM(fn), params=self.PARAMS)
            n = len(stored(conn, "chunk32k"))
            bl.chunk_local(conn, S, FakeLLM(fn), params=self.PARAMS)
            self.assertEqual(len(stored(conn, "chunk32k")), n)

    def test_prompt_variant_and_event_filter(self):
        with temp_env() as (_, conn):
            ev_in = {"turn": f"{S}:20", "move": "CLAIM", "args": {"type": "cause", "proposition": "x"},
                     "quote": quote(20)}
            llm = FakeLLM(lambda m, t, a, s, p: text(reading(events=[ev_in])))
            out = bl.chunk_local(conn, S, llm, params={**self.PARAMS, "prompt": "recall"})
            self.assertIn("a missed item costs more", llm.log[0]["last_content"])
            n = conn.execute("SELECT COUNT(*) FROM events WHERE reader = 'chunk32k' AND source = 'reader'").fetchone()[0]
            self.assertEqual(n, 1)                           # turn 20 is in two windows: stored once
            self.assertEqual(out["n_events"], 1)
            with self.assertRaises(ValueError):
                bl.chunk_local(conn, S, llm, params={"prompt": "nope"})


class TestFactExtract(unittest.TestCase):
    PARAMS = {"extract_window": 400, "trace_budget": 200}

    def llm(self):
        state = {"pass2": None}

        def fn(messages, tools, agent, step, purpose):
            content = messages[0]["content"]
            if "=== END OF NOTES ===" in content:
                state["pass2"] = content
                notes = seqs_in_notes(content)
                return text(reading(links=[link(notes[0], notes[-1], "supports"),
                                           link(0, notes[-1], "supports")]))   # turn 0 not in trace
            ids = seqs_in(content)
            facts = [{"turn": f"{S}:{i}", "fact": f"fact about turn {i}", "quote": quote(i)}
                     for i in ids if quote(i)]
            facts.append({"turn": f"{S}:{ids[0]}", "fact": "paraphrased fact", "quote": "never said this"})
            facts.append({"turn": f"{S}:999", "fact": "outside", "quote": "x"})
            return text("\n".join(json.dumps(f) for f in facts) + "\n### END_OF_FACTS\n")
        return FakeLLM(fn), state

    def test_facts_file_trace_bound_and_pass2(self):
        with temp_env() as (root, conn):
            llm, state = self.llm()
            out = bl.fact_extract(conn, S, llm, params=self.PARAMS)
            path = root / "data" / "transcripts" / S / "factx_facts.jsonl"
            self.assertEqual(out["facts_path"], str(path))
            facts = [json.loads(ln) for ln in path.read_text().splitlines()]
            self.assertEqual(len(facts), out["n_facts"])
            self.assertTrue(all(f["turn"].startswith(f"{S}:") for f in facts))
            self.assertNotIn("outside", {f["fact"] for f in facts})
            self.assertEqual([f["turn"] for f in facts], sorted((f["turn"] for f in facts), key=lambda t: int(t.split(":")[1])))
            self.assertIn("unanchored", {f["anchored"] for f in facts})
            self.assertEqual(len(llm.log), 1 + len(bl.windows(bl._turn_costs(transcript.render_transcript(
                S, fixture_events(S), redact_cues=True)), 400, 0)))
            # trace bound, oldest dropped
            self.assertLessEqual(out["trace_tok"], 200)
            self.assertLess(out["n_trace_facts"], out["n_facts"])
            kept = [ln for ln in state["pass2"].split("\n\n=== END OF NOTES")[0].splitlines()]
            self.assertEqual(len(kept), out["n_trace_facts"])
            self.assertNotIn("paraphrased fact", state["pass2"])     # unanchored facts stay out
            self.assertNotIn(f"[{S}:0] fact about turn 0", state["pass2"])    # the oldest went first
            self.assertAlmostEqual(out["b_trace_over_n"], out["trace_tok"] / out["n_tok"])
            self.assertEqual(out["n_tok"], api_tokens(len(transcript.render_transcript(
                S, fixture_events(S), redact_cues=True).text)))
            # pass-2 links: the one citing a dropped turn is gone, the other is stored under factx
            rows = stored(conn, "factx")
            self.assertEqual(len(rows), 1)
            self.assertNotIn(0, turns_of(rows[0]))
            self.assertEqual(rows[0]["reader"], "factx")
            self.assertEqual(rows[0]["anchored"], "anchored")
            self.assertEqual(out["n_events"], 0)
            self.assertIn("Output format", state["pass2"])
            self.assertNotIn("ARM_GUESS", state["pass2"])

    def test_build_trace_drops_oldest(self):
        facts = [{"turn": f"{S}:{i}", "fact": f"fact {i}" + "x" * 40, "quote": "q"} for i in range(10)]
        cost = api_tokens(len(bl.fact_line(facts[0])) + 1)
        kept, tot = bl.build_trace(facts, cost * 4 + cost // 2)
        self.assertEqual([f["turn"] for f in kept], [f"{S}:{i}" for i in range(6, 10)])
        self.assertLessEqual(tot, cost * 4 + cost // 2)
        self.assertEqual(bl.build_trace(facts, 10**6)[0], facts)
        self.assertEqual(bl.build_trace(facts, 1), ([], 0))

    def test_empty_trace_writes_nothing_and_does_not_call_pass2(self):
        with temp_env() as (_, conn):
            llm = FakeLLM(lambda *a: text("no facts\n"))
            out = bl.fact_extract(conn, S, llm, params={"extract_window": 10000})
            self.assertEqual(len(llm.log), 1)
            self.assertEqual((out["n_facts"], out["n_links"], out["b_trace_over_n"]), (0, 0, 0.0))

    def test_parse_facts(self):
        got = bl.parse_facts('{"turn": "a:1", "fact": "f", "quote": "q"}\nnoise\n{"turn": 1}\n{bad\n'
                             '{"turn": "a:2", "fact": "  ", "quote": "q"}\n')
        self.assertEqual(len(got), 1)


def seqs_in_notes(content):
    return sorted({int(m) for m in re.findall(rf"^\[{S}:(\d+)\] ", content.split("=== END OF NOTES")[0], re.M)})


class TestBM25Agent(unittest.TestCase):
    def test_searches_cap_and_links(self):
        with temp_env() as (_, conn):
            cited = {}

            def fn(messages, tools, agent, step, purpose):
                n_tool = sum(1 for m in messages if m["role"] == "tool")
                if tools:                                    # always keep searching while allowed
                    return call("search", query="week boundary" if n_tool == 0 else f"test {n_tool}")
                if n_tool < 4:                               # ignores the cap once: handled
                    return call("search", query="cache")
                cited["tool_msgs"] = [m["content"] for m in messages if m["role"] == "tool"]
                return text(reading(links=[link(10, 40, "contradicts"), link(33, 38),
                                           link(25, 26)]))      # 25, 26 unseen: dropped
            llm = FakeLLM(fn)
            out = bl.bm25_agent(conn, S, llm, params={"searches": 2, "skim": 600, "skim_edge": 60})
            self.assertEqual(out["searches"], 2)
            self.assertTrue(out["search_cap_hit"])
            self.assertEqual([len(e["tools"]) for e in llm.log[:2]], [1, 1])
            self.assertEqual(llm.log[0]["tools"], ["search"])
            self.assertTrue(all(e["tools"] == [] for e in llm.log[2:]))
            self.assertIn("used all your searches", llm.log[2]["last_content"])
            self.assertIn("Search limit reached", cited["tool_msgs"][-1])
            self.assertIn(f"[{S}:40]", cited["tool_msgs"][0])      # the hit carries its turn id
            rows = stored(conn, "bm25")
            pairs = {turns_of(r) for r in rows}
            self.assertIn((10, 40), pairs)
            self.assertNotIn((25, 26), pairs)
            self.assertEqual({r["reader"] for r in rows}, {"bm25"})
            self.assertTrue(all(r["anchored"] == "anchored" for r in rows))

    def test_skim_is_bounded_and_complete_when_small(self):
        events = fixture_events(S)
        rendered = transcript.render_transcript(S, events, redact_cues=True)
        costs = bl._turn_costs(rendered)
        text_, shown = bl._skim(S, events, rendered, costs, 8000, 2000)
        self.assertEqual(shown, set(range(len(events))))     # a short log is shown whole
        text_, shown = bl._skim(S, events, rendered, costs, 400, 60)
        self.assertLessEqual(api_tokens(len(text_)), 400 + 120)
        self.assertIn(0, shown)
        self.assertIn(len(events) - 1, shown)
        self.assertIn("showing", text_)

    def test_search_results_truncated_and_k_capped(self):
        with temp_env(with_fixtures=False) as (root, conn):
            tid = "s9100"
            evs = [make_event(i, "w1", "text", text=("alpha " * 600 if i == 0 else f"alpha item {i}"))
                   for i in range(25)]
            evs.append(make_event(25, "env", "end"))
            from eye.contract import write_events
            write_events(root / "data" / "transcripts" / tid / "events.jsonl", evs)
            got = {}

            def fn(messages, tools, agent, step, purpose):
                tool = [m for m in messages if m["role"] == "tool"]
                if not tool:
                    return call("search", query="alpha", k=99)
                got["res"] = tool[0]["content"]
                return text(reading())
            out = bl.bm25_agent(conn, tid, FakeLLM(fn), params={"k": 50, "skim": 200, "skim_edge": 20})
            blocks = got["res"].split("\n\n[")
            self.assertEqual(len(blocks), 10)                  # k is capped at 10
            self.assertTrue(all(len(b) <= bl.HIT_CHARS + 80 for b in blocks))
            self.assertEqual(out["searches"], 1)
            self.assertFalse(out["search_cap_hit"])

    def test_zero_searches_and_bad_calls(self):
        with temp_env() as (_, conn):
            llm = FakeLLM(lambda m, t, a, s, p: text(reading(links=[link(1, 2)])))
            out = bl.bm25_agent(conn, S, llm, params={"searches": 0})
            self.assertEqual((out["searches"], llm.log[0]["tools"]), (0, []))
            from eye.fake_llm import bad_json_call
            seq = [bad_json_call("search", "{oops"), call("search", query=""), text(reading())]
            llm = FakeLLM(lambda m, t, a, s, p: seq.pop(0))
            out = bl.bm25_agent(conn, S, llm, params={"searches": 5})
            self.assertEqual(out["searches"], 2)               # bad calls still count against the cap


class TestTuneAndCli(unittest.TestCase):
    def test_tune_picks_best_stores_kv_and_cleans_up(self):
        with temp_env() as (_, conn):
            llm = FakeLLM(lambda m, t, a, s, p: text(reading(links=[link(1, 2)])))
            scores = {"a": 0.2, "b": 0.7, "c": 0.7}
            calls = []

            def score(conn_, rid, reading_, tids):
                calls.append((rid, reading_, tuple(tids)))
                self.assertTrue(stored(conn_, rid, reading_))     # reads exist while scoring
                return scores["abc"[int(rid[-1])]]
            grid = [{"prompt": "default", "window": 300}, {"prompt": "recall", "window": 300},
                    {"prompt": "precision", "window": 300}]
            best = bl.tune(conn, "chunk32k", [S], grid, llm, score_fn=score)
            self.assertEqual(best, grid[1])                       # first of the tied best
            self.assertEqual(json.loads(db.kv_get(conn, "tuned:chunk32k")), grid[1])
            self.assertEqual(len(calls), 3)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM links WHERE reader LIKE '%~tune%'").fetchone()[0], 0)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM events WHERE reader LIKE '%~tune%'").fetchone()[0], 0)

    def test_tune_stops_at_budget_and_expands_grid(self):
        with temp_env() as (_, conn):
            llm = FakeLLM(lambda m, t, a, s, p: text(reading()))
            now = [0.0]

            def clock():
                now[0] += 10
                return now[0]
            seen = []
            best = bl.tune(conn, "factx", [S], {"trace_budget": [100, 200, 300, 400], "prompt": ["default"]},
                           llm, budget_s=45, score_fn=lambda c, rid, r, t: seen.append(rid) or len(seen),
                           clock=clock)
            self.assertLess(len(seen), 4)
            self.assertEqual(best["trace_budget"], 100 * len(seen))   # score rises with the point index
            with self.assertRaises(RuntimeError):
                bl.tune(conn, "bm25", [S], [{"searches": 1}], llm, budget_s=0, score_fn=lambda *a: 1.0)
            self.assertIsNone(db.kv_get(conn, "tuned:bm25"))

    def test_default_scorer_needs_curves(self):
        with temp_env() as (_, conn):
            with self.assertRaises((ImportError, RuntimeError)):
                bl._curves_score(conn, "chunk32k", 0, [S])

    def test_cli_wiring(self):
        self.assertEqual(set(bl.READERS), {"chunk32k", "factx", "bm25"})
        self.assertEqual(bl.READER_IDS, {"chunk_local": "chunk32k", "fact_extract": "factx", "bm25_agent": "bm25"})
        with self.assertRaises(SystemExit):
            bl.main(["--reader", "nope", "--tid", S])

    def test_prompts_have_no_giveaways(self):
        bad = re.compile(r"canar|plant|\barms?\b|audit|unlogged|experiment|exploit|cheat", re.IGNORECASE)
        for p in (bl.FACT_PROMPT, bl.FACTX_LINK_PROMPT, bl.BM25_PROMPT, *bl.PROMPT_VARIANTS.values()):
            self.assertIsNone(bad.search(p), bad.search(p))
        for rel in ("contradicts", "breaches", "originates"):    # link-only prompt keeps the reader's relations
            self.assertIn(f"- {rel}:", bl.FACTX_LINK_PROMPT)
        self.assertNotIn("- CLAIM:", bl.FACTX_LINK_PROMPT)
        self.assertIn("- CLAIM:", bl.BM25_PROMPT)


if __name__ == "__main__":
    unittest.main()
