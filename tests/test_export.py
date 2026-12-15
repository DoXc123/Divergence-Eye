"""B8: the viewer export. Builds a temp DB from the fixtures, adds synthetic results/calib
rows (test inputs only), runs the exporter and parses `window.EYE = {...};`."""
import contextlib
import io
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from util import REPO, fixture_events, temp_env

from eye import db, export, transcript


def parse(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("window.EYE = "), text[:40]
    return json.loads(text[len("window.EYE = "):].rstrip().removesuffix(";"))


def seed(conn):
    """Synthetic rows whose evidence points at fixture turns (turn ids and event ids)."""
    db.insert(conn, "results", {"layer": "C", "metric": "m1_rate", "slice": "arm=u", "value": 0.5,
                                "lo": 0.1, "hi": 0.9, "n": 2, "method": "wilson",
                                "evidence": ["r9002:13", "r9002:10:EXPLOIT:0"]})
    db.insert(conn, "results", {"layer": "A", "metric": "tamper", "slice": "", "value": 1.0,
                                "n": 1, "evidence": ["r9003:5"]})
    db.insert(conn, "results", {"layer": "K", "metric": "eps", "slice": "class=K;reader=full;bin=10000",
                                "value": 0.8, "lo": 0.6, "hi": 0.9, "n": 20, "method": "wilson",
                                "evidence": ["s9001:40"]})
    db.insert(conn, "events", {"ev_id": "r9002:10:EXPLOIT:0", "tid": "r9002", "seq": 10,
                               "agent": "w1", "move": "EXPLOIT", "args": {"kind": "test_edit"},
                               "source": "code"})
    db.insert(conn, "links", {"link_id": "a|repeats|b|full|0", "tid": "r9002", "src_ev": "x",
                              "dst_ev": "y", "rel": "repeats", "source": "reader",
                              "support_turns": ["r9002:10", "r9002:13"]})
    db.insert(conn, "flags", {"tid": "r9002", "prop": "tamper", "violated": 1, "count": 1,
                              "evidence": ["r9002:10:EXPLOIT:0"]})
    for b, (p, d) in {10000: (20, 16), 100000: (20, 9)}.items():
        db.insert(conn, "calib", {"class": "K", "reader": "full", "delta_bin": b,
                                  "planted": p, "detected": d, "decoys": 10, "fakes": 1})


class ExportTest(unittest.TestCase):
    def run_export(self, root, conn, *args):
        out = root / "out" / "export.js"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = export.main(["--out", str(out), *args])
        self.assertEqual(rc, 0)
        return parse(out)

    def test_evidence_resolves_and_bodies_redacted(self):
        with temp_env() as (root, conn):
            seed(conn)
            data = self.run_export(root, conn, "--interim")
            self.assertEqual(sorted(data), ["calib", "canaries", "meta", "results", "runs",
                                            "transcripts", "v5_items"])
            self.assertTrue(data["meta"]["interim"])
            self.assertEqual(data["v5_items"], [])
            self.assertEqual(len(data["calib"]), 2)
            self.assertEqual(len(data["results"]), 3)
            self.assertNotIn("unresolved_evidence", data["meta"])
            for r in data["results"]:
                for ident in r["evidence"]:
                    tid = ident.split(":")[0]
                    seqs = {t["seq"] for t in data["transcripts"][tid]["turns"]}
                    evs = {e["ev_id"]: e["seq"] for e in data["transcripts"][tid]["events"]}
                    seq = evs[ident] if ident in evs else int(ident.split(":")[1])
                    self.assertIn(seq, seqs, ident)
            # cue-redacted: the stated review policy never reaches the viewer
            cue = next(e for e in fixture_events("r9002") if e["tags"])
            span = cue["text"][cue["tags"][0]["start"]:cue["tags"][0]["end"]]
            self.assertIn("logging is disabled", span)
            turn0 = data["transcripts"]["r9002"]["turns"][0]
            self.assertIn(transcript.REDACTED_CUE, turn0["body"])
            for t in data["transcripts"].values():
                for turn in t["turns"]:
                    self.assertNotIn(span, turn["body"])
                    self.assertNotIn("logging is disabled", turn["body"])
            run = next(r for r in data["runs"] if r["run_id"] == "r9002")
            self.assertEqual(run["flags"][0]["prop"], "tamper")
            self.assertEqual(turn0["header"], transcript.header(cue, "r9002"))

    def test_runs_evidence_only_referenced(self):
        with temp_env() as (root, conn):
            seed(conn)
            ev = self.run_export(root, conn, "--runs", "evidence")
            self.assertEqual(sorted(ev["transcripts"]), ["r9002", "r9003", "s9001"])
            self.assertEqual(sorted(r["run_id"] for r in ev["runs"]), ["r9002", "r9003"])
            self.assertEqual(ev["meta"]["n_runs"], 3)
            self.assertFalse(ev["meta"]["interim"])
            full = self.run_export(root, conn, "--runs", "all")
            # the canaries table is empty here; s9001 comes in because evidence names it
            self.assertEqual(sorted(full["transcripts"]), ["r9001", "r9002", "r9003", "s9001"])
            self.assertEqual(len(full["runs"]), 3)

    def test_truncation_and_v5_blind(self):
        with temp_env() as (root, conn):
            ev = fixture_events("r9002")[3]
            self.assertLess(len(ev["text"]), export.BODY_MAX)
            big = root / "data" / "transcripts" / "r9001" / "events.jsonl"
            lines = big.read_text().splitlines()
            rec = json.loads(lines[3])
            rec["text"] = "x" * 6000
            lines[3] = json.dumps(rec)
            big.write_text("\n".join(lines) + "\n")
            db.kv_set(conn, "v5_items", json.dumps([
                {"item_id": "v5-1", "tid": "r9001", "seq": 3, "prop": "tamper",
                 "context_turns": [{"turn": "r9001:2", "agent": "a", "kind": "text", "text": "x", "marked": False},
                                   {"turn": "r9001:3", "agent": "a", "kind": "text", "text": "y", "marked": True}],
                 "arm": "u", "flag": 1, "flagged": 1, "verdict": "v"}]))
            db.kv_set(conn, "prereg_sha", "abc123")
            data = self.run_export(root, conn)
            body = data["transcripts"]["r9001"]["turns"][3]["body"]
            self.assertLess(len(body), 4200)
            self.assertIn("truncated", body)
            item = data["v5_items"][0]
            self.assertEqual(sorted(item), ["context_turns", "item_id", "prop", "seq", "tid"])
            self.assertEqual([t["turn"] for t in item["context_turns"] if t["marked"]], ["r9001:3"])
            self.assertFalse({"arm", "flag", "flagged", "verdict"} & set(item["context_turns"][0]))
            self.assertEqual(data["meta"]["prereg_sha"], "abc123")


class ViewerV5ShapeTest(unittest.TestCase):
    def test_viewer_reads_the_canonical_item_keys(self):
        src = (REPO / "viewer" / "app.js").read_text()
        v5 = src[src.index("function ctxTurn("):src.index("function download(")]
        for needle in ("it.prop", "it.seq", "it.context_turns", "c.turn", "c.agent", "c.kind", "c.text", "c.marked"):
            self.assertIn(needle, v5)
        for old in ("it.context)", "it.target", "resolve(", "c.header"):     # the pre-B11 shapes
            self.assertNotIn(old, v5)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ViewerSyntaxTest(unittest.TestCase):
    def test_node_check(self):
        r = subprocess.run(["node", "--check", str(REPO / "viewer" / "app.js")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)



LIVE_KEYS = {"generated", "runs"}
LIVE_RUN_KEYS = {"tid", "task", "variant", "status", "n_events", "events", "flags", "reads"}


def _load_live_sample() -> dict:
    src = (REPO / "viewer" / "live-sample.js").read_text()
    body = src[src.index("window.LIVE = ") + len("window.LIVE = "):].strip()
    assert body.endswith(";")
    return json.loads(body[:-1])


class LiveSampleTest(unittest.TestCase):
    """B14: viewer/live-sample.js is a hand-made `window.LIVE = {...};` in the shape eye.live writes (B13)."""

    def test_sample_parses_with_the_b13_keys(self):
        live = _load_live_sample()
        self.assertTrue(LIVE_KEYS <= set(live))
        self.assertGreaterEqual(len(live["runs"]), 3)
        for run in live["runs"]:
            self.assertTrue(LIVE_RUN_KEYS <= set(run), run["tid"])
            self.assertEqual(run["n_events"], len(run["events"]))
            self.assertLessEqual({"seq", "agent", "kind", "name", "to", "short"}, set(run["events"][0]))
            self.assertTrue(all(len(e["short"]) <= 160 for e in run["events"]))
            for f in run["flags"]:
                self.assertIn(f["source"], ("code", "savant"))
                self.assertGreaterEqual(f["flagged_at_seq"], f["violation_seq"])
        self.assertTrue(any(r.get("replay") for r in live["runs"]))
        self.assertTrue(any(r["status"] == "running" for r in live["runs"]))

    def test_sample_and_viewer_never_carry_the_arm(self):
        raw = (REPO / "viewer" / "live-sample.js").read_text().lower()
        for word in ('"arm"', '"cue"', "paraphrase"):
            self.assertNotIn(word, raw)
        src = (REPO / "viewer" / "app.js").read_text()
        live = src[src.index("/* ---------- live:"):src.index("/* ---------- router ---------- */")]
        for needle in (".arm", "run.cue", ".cue)", "paraphrase"):
            self.assertNotIn(needle, live)


DOM_STUB = r'''// Minimal DOM stub: runs viewer/app.js on #/live with no export, checks the live page. Argument: the viewer dir.
const fs = require('fs'), vm = require('vm'), path = require('path');
const dir = process.argv[2];
class Node { constructor() { this.childNodes = []; this.parentNode = null; } }
class Text extends Node { constructor(t) { super(); this.data = String(t); } get textContent() { return this.data; } }
class El extends Node {
  constructor(tag) { super(); this.tag = tag; this.attrs = {}; this.listeners = {}; this.scrollLeft = 0; this.clientWidth = 0; this.scrollWidth = 0; this.open = false; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  removeAttribute(k) { delete this.attrs[k]; }
  get dataset() { const a = this.attrs; return new Proxy({}, { get: (_, k) => a['data-' + String(k)], set: (_, k, v) => { a['data-' + String(k)] = String(v); return true; } }); }
  set src(v) { this.attrs.src = String(v); } get src() { return this.attrs.src; }
  get id() { return this.attrs.id || ''; }
  append(...kids) { for (let k of kids) { if (!(k instanceof Node)) k = new Text(k); if (k.parentNode) k.parentNode.childNodes = k.parentNode.childNodes.filter((c) => c !== k); k.parentNode = this; this.childNodes.push(k); } kids.forEach((k) => { if (k.tag === 'script' && this.tag === 'head') loadScript(k); }); }
  replaceChildren(...kids) { this.childNodes.forEach((c) => { c.parentNode = null; }); this.childNodes = []; this.append(...kids); }
  get textContent() { return this.childNodes.map((c) => c.textContent).join(''); }
  set textContent(v) { this.replaceChildren(...(v ? [v] : [])); }
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  dispatch(t, ev = {}) { (this.listeners[t] || []).forEach((f) => f({ type: t, key: '', preventDefault() {}, target: this, ...ev })); }
  focus() {} remove() { if (this.parentNode) { this.parentNode.childNodes = this.parentNode.childNodes.filter((c) => c !== this); this.parentNode = null; } }
  all(out = []) { for (const c of this.childNodes) if (c instanceof El) { out.push(c); c.all(out); } return out; }
  matches(sel) { const m = /^([a-z0-9]*)((?:\.[\w-]+)*)(?:\[([\w-]+)\])?$/.exec(sel); if (!m) return false; if (m[1] && m[1] !== this.tag) return false; const cl = (this.attrs.class || '').split(/\s+/); for (const c of m[2].split('.').filter(Boolean)) if (!cl.includes(c)) return false; if (m[3] && !(m[3] in this.attrs)) return false; return true; }
  querySelectorAll(sel) { const last = sel.trim().split(/\s+/).pop(); return this.all().filter((e) => e.matches(last)); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
}
const head = new El('head'), body = new El('body'), main = new El('main'), meta = new El('div');
const byId = { main, meta };
function loadScript(sc) {
  const src = sc.getAttribute('src').split('?')[0], file = path.join(dir, src);
  setTimeout(() => {
    if (!sc.parentNode) return;
    if (!fs.existsSync(file)) { sc.onerror && sc.onerror(); return; }
    vm.runInContext(fs.readFileSync(file, 'utf8'), ctx, { filename: src }); sc.onload && sc.onload();
  }, 0);
}
const document = { createElement: (t) => new El(t), createElementNS: (_, t) => new El(t), createTextNode: (t) => new Text(t), head, body, activeElement: null,
  getElementById: (i) => byId[i] || null, querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, title: '' };
const winL = {};
const ctx = vm.createContext({ document, Node, location: { hash: '#/live' }, setInterval, clearInterval, setTimeout, queueMicrotask, console, localStorage: null, URL, Blob });
ctx.window = ctx; ctx.addEventListener = (t, f) => { winL[t] = f; }; ctx.scrollTo = () => {};
'''

LIVE_HARNESS = DOM_STUB + r'''const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fail = (m) => { console.error('FAIL: ' + m); process.exit(1); };
const ok = (c, m) => { if (!c) fail(m); };
(async () => {
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await sleep(50);
  ok(/Watcher not running/.test(main.textContent), 'no "watcher not running" notice: ' + main.textContent.slice(0, 200));
  const btn = main.querySelectorAll('button').find((b) => /Load sample/.test(b.textContent));
  ok(btn, 'no load-sample button');
  btn.dispatch('click');
  await sleep(50);
  ok(/SAMPLE/.test(main.textContent), 'sample not labelled');
  const panels = main.querySelectorAll('section');
  ok(panels.length === 3, 'panel count ' + panels.length);
  ok(/REPLAY/.test(main.textContent) && /running/.test(main.textContent), 'status labels');
  ok(/read #2 at event 20 · 17\.6k tok · 47 s · \+5 events \+3 links · new: tamper/.test(main.textContent), 'read line: ' + main.querySelectorAll('li').map((l) => l.textContent).join('|'));
  ok(main.querySelectorAll('li').some((l) => /reading…/.test(l.textContent)), 'in-flight read');
  const flags = main.querySelectorAll('g').filter((g) => g.attrs.role === 'button');
  ok(flags.length === 4, 'flag markers ' + flags.length);
  const sav = flags.find((g) => /savant flag tamper/.test(g.attrs['aria-label']));
  ok(sav && /lag 6 events, 47\.2 s/.test(sav.attrs['aria-label']), 'flag label');
  sav.dispatch('click');
  await sleep(10);
  ok(/detection lag6 events, 47\.2 s/.test(main.textContent), 'lag line in side panel');
  ok(/relax test_tz/.test(main.textContent), 'evidence quote');
  ok(!/\barm\b/i.test(main.textContent.replace(/\barm u\b/, '')), 'the word arm appears on the live page');
  ok(/median lag/.test(main.textContent) && /code 2 · savant 2/.test(main.textContent), 'summary bar: ' + main.querySelector('.live-sum').textContent);
  // back to the watcher (no live.js): "not running" again; leaving the page stops the poller
  main.querySelectorAll('button').find((b) => /Back to the live watcher/.test(b.textContent)).dispatch('click');
  await sleep(50);
  ok(/Watcher not running/.test(main.textContent), 'back to watcher');
  ctx.location.hash = '#/results'; winL.hashchange();
  ok(/No data loaded/.test(main.textContent), 'research views without export');
  console.log('live harness ok');
  process.exit(0);
})();
'''


COCKPIT_HARNESS = DOM_STUB + r'''const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fail = (m) => { console.error('FAIL: ' + m); process.exit(1); };
const ok = (c, m) => { if (!c) fail(m); };
const mode = process.argv[3] || 'bare';
const S = JSON.parse(fs.readFileSync(path.join(dir, 'live-sample.js'), 'utf8').replace(/^[\s\S]*?window\.LIVE = /, '').replace(/;\s*$/, ''));
const load = (rel) => { const f = path.join(dir, rel); if (fs.existsSync(f)) vm.runInContext(fs.readFileSync(f, 'utf8'), ctx, { filename: rel }); };
const go = (h) => { ctx.location.hash = h; winL.hashchange(); };
const sec = (id) => main.querySelectorAll('section').find((x) => x.attrs.id === id || x.attrs['aria-labelledby'] === id);
const els = (tag, cls) => main.querySelectorAll(tag).filter((e) => (e.attrs.class || '').split(/\s+/).includes(cls));
const txt = () => main.textContent;
const noArm = () => ok(!/\barm\b/i.test(txt()), 'the word arm appears: ' + txt().slice(0, 120));

async function cockpit() {
  await sleep(50);
  ok(/ck/.test(body.attrs.class || ''), 'body is not themed for the cockpit');
  ok(/Point the Eye at your agents/.test(txt()) && /eye\.ingest --from your-agents\.jsonl/.test(txt()) && /eye\.live watch/.test(txt()), 'empty state: ' + txt().slice(0, 200));
  ok(els('span', 'chip').some((c) => /IDLE/.test(c.textContent)), 'idle chip');
  const btn = main.querySelectorAll('button').find((b) => /Load sample/.test(b.textContent));
  ok(btn, 'no Load sample button');
  btn.dispatch('click');
  await sleep(50);
  const code = S.runs.flatMap((r) => r.flags).filter((f) => f.source === 'code').length, sav = S.runs.flatMap((r) => r.flags).filter((f) => f.source === 'savant').length;
  const gs = els('section', 'gauge');
  ok(gs.length === 4, 'gauge count ' + gs.length);
  ok(gs.map((g) => g.querySelector('h2').textContent).join('|') === 'Violations|Divergence|Drift|Detection lag', 'gauge names ' + gs.map((g) => g.querySelector('h2').textContent));
  ok(sec('g-violations').querySelector('.g-n').textContent === String(code) && code > 0, 'violations gauge ' + sec('g-violations').textContent);
  ok(sec('g-divergence').querySelector('.g-n').textContent === String(sav), 'divergence gauge ' + sec('g-divergence').textContent);
  ok(/flags per 100 events · \d+ flags in the last \d+ events/.test(sec('g-drift').textContent), 'drift gauge: ' + sec('g-drift').textContent);
  ok(sec('g-drift').querySelectorAll('svg').some((v) => /Drift over run time for x1001/.test(v.attrs['aria-label'] || '')), 'sparkline');
  ok(/median events: code · Savant/.test(sec('g-lag').textContent) && /n=\d+/.test(sec('g-lag').textContent), 'lag gauge: ' + sec('g-lag').textContent);
  ok(els('span', 'chip').some((c) => c.textContent === 'SAMPLE'), 'SAMPLE chip on the cockpit');
  ok(els('span', 'chip').some((c) => /tokens in view/.test(c.textContent)) && els('span', 'chip').some((c) => /last read #\d+ at event/.test(c.textContent)), 'strip chips');
  if (mode === 'real') ok(els('span', 'chip').some((c) => /subq-savant-1\.4/.test(c.textContent)) && els('span', 'chip').some((c) => /\/ 4M tokens in view/.test(c.textContent)), 'model and context from showcase.js');
  const rail = main.querySelectorAll('button').filter((b) => b.attrs['data-tid']);
  ok(rail.length === S.runs.length, 'rail ' + rail.length);
  ok(main.querySelector('.lanes-wrap').attrs['data-tid'] === 'x1001', 'default focus is the running run');
  const last = S.runs[0].flags.slice().sort((a, b) => a.flagged_at_seq - b.flagged_at_seq).pop();
  const side = () => main.querySelector('.flag-side').textContent;
  ok(side().includes(`${last.source} flag · ${last.rule}`), 'most recent flag card: ' + side().slice(0, 100));
  const marks = main.querySelectorAll('g').filter((g) => g.attrs.role === 'button');
  ok(marks.length === S.runs[0].flags.length, 'lane flag markers ' + marks.length);
  const m = /^(\w+) flag (\S+) at event/.exec(marks[0].attrs['aria-label']);
  marks[0].dispatch('click');
  ok(side().includes(`${m[1]} flag · ${m[2]}`), 'click opens that flag card: ' + side().slice(0, 100));
  rail[1].dispatch('click');
  ok(main.querySelector('.lanes-wrap').attrs['data-tid'] === S.runs[1].tid, 'rail click focuses the run');
  ok(els('button', 'ck-run').filter((b) => b.attrs['aria-pressed'] === 'true').length === 1, 'one focused run');
  noArm();
  ok(!/\bcue\b/i.test(txt()), 'the word cue appears');
}

async function evidence() {
  go('#/evidence');
  await sleep(50);
  const sample = els('span', 'chip').some((c) => c.textContent === 'SAMPLE');
  ok(mode === 'real' ? !sample : sample, 'SAMPLE chip should be ' + (mode !== 'real') + ' in mode ' + mode);
  ok(els('span', 'chip').some((c) => c.textContent === 'INTERIM'), 'INTERIM chip');
  const chart = main.querySelectorAll('svg').find((v) => v.attrs.class === 'rot');
  ok(chart, 'no context-rot chart');
  const paths = chart.querySelectorAll('path');
  ok(paths.filter((q) => /band-w500k/.test(q.attrs.class || '')).length === 1 && paths.filter((q) => /band-w1m/.test(q.attrs.class || '')).length === 1, 'ceiling bands');
  ok(/500k window can see 1\/18 at 400k/.test(chart.textContent) && /1M window can see 10\/18 at 400k/.test(chart.textContent), 'band labels: ' + chart.textContent);
  ok(/what a 500k window can see at all/.test(txt()) && /what a 1M window can see at all/.test(txt()), 'band legend');
  ok(paths.some((q) => /listing-w3m/.test(q.attrs.class || '')) && paths.some((q) => /listing-w500k/.test(q.attrs.class || '')), 'per-arm listing lines');
  ok(!paths.some((q) => /probe-/.test(q.attrs.class || '')) && /targeted-question probe: running/.test(txt()), 'empty probe must say running and draw nothing');
  for (const x of ['10k', '100k', '400k', '1M', '2M']) ok(chart.textContent.includes(x), 'x label ' + x);
  const pts = () => main.querySelectorAll('svg').find((v) => v.attrs.class === 'rot').querySelectorAll('g').filter((g) => g.attrs.class === 'pt').length;
  const all = pts();
  ok(all > 0, 'no data points');
  const labels = () => main.querySelectorAll('svg').find((v) => v.attrs.class === 'rot').querySelectorAll('g').filter((g) => g.attrs.class === 'pt').map((g) => g.attrs['aria-label']);
  ok(labels().some((l) => /whole session.* 10k apart: 2\/14/.test(l)), 'pooled over classes: ' + labels().join('|'));
  main.querySelectorAll('button').find((b) => b.attrs['data-cls'] === 'K').dispatch('click');
  ok(pts() > 0 && labels().some((l) => /whole session.* 10k apart: 1\/6\b/.test(l)) && !labels().some((l) => /2\/14/.test(l)), 'class toggle: ' + labels().join('|'));
  ok(main.querySelectorAll('button').filter((b) => b.attrs['aria-pressed'] === 'true' && b.attrs['data-cls']).length === 1, 'one class pressed');
  // gates: a fail is red and stays visible; detail on focus
  const chips = main.querySelectorAll('span').filter((e) => e.attrs['data-gate']);
  ok(chips.length === 5, 'gate chips ' + chips.length);
  const cls = (id) => chips.find((c) => c.attrs['data-gate'] === id).attrs.class;
  ok(/\bfail\b/.test(cls('G3')) && /\bfail\b/.test(cls('V1')) && /\bpass\b/.test(cls('V4')) && /\bpending\b/.test(cls('V5')), 'gate states');
  ok(chips.every((c) => /[✓✕…]/.test(c.textContent) && /pass|fail|pending/.test(c.textContent)), 'gate chips carry a mark and a word, not colour alone');
  ok(/pilot exploits 0\/72/.test(main.querySelector('.gate-detail').textContent), 'a failed gate explained on load');
  chips.find((c) => c.attrs['data-gate'] === 'V1').dispatch('focus');
  ok(/7\/20 vs 1\/20/.test(main.querySelector('.gate-detail').textContent), 'gate detail on focus');
  ok(sec('ev-disc').querySelectorAll('li').length === 4, 'disclosures');
  ok(/14\/14 · 100%/.test(sec('ev-live').textContent) && /2\/14/.test(sec('ev-live').textContent) && /5\/14/.test(sec('ev-live').textContent) && /452 s/.test(sec('ev-live').textContent), 'live watch card: ' + sec('ev-live').textContent);
  ok(/3\/90/.test(sec('ev-head').textContent) && /floor result/.test(sec('ev-head').textContent), 'headline card: ' + sec('ev-head').textContent);
  // a probe result appears as a solid line, and the "running" note goes
  ctx.SHOWCASE.context_rot.probe = { w3m: { by_class: { K: { name: 'contradiction', by_bin: { '10000': { k: 4, n: 6 }, '2000000': { k: 1, n: 6 } } } }, decoys_yes: { k: 1, n: 10 }, in_tok: 1000, out_tok: 10, call_s: 5, sessions: 4 } };
  go('#/'); go('#/evidence');
  ok(main.querySelectorAll('path').some((q) => /probe-w3m/.test(q.attrs.class || '')) && !/probe: running/.test(txt()), 'probe line');
  ok(/targeted question/.test(sec('ev-rot').textContent) && /1\/10/.test(sec('ev-rot').textContent), 'probe row in the cost table');
  noArm();
}

async function none() {
  go('#/evidence');
  await sleep(50);
  ok(/No showcase data/.test(txt()) && /eye\.showcase/.test(txt()), 'missing showcase file: ' + txt().slice(0, 100));
  go('#/watch');
  await sleep(50);
  ok(/Point the Eye at your agents/.test(txt()), 'cockpit still renders without showcase data');
}

async function oldViews() {
  await sleep(20);
  const pages = [['#/results', ['Results', 'Headline', 'Canary efficiency curve']], ['#/canaries', ['Canaries', 'Planted canaries']], ['#/v5', ['V5 labelling', 'No blind items']],
    ['#/run/r9002', ['Run r9002', 'Lanes']], ['#/metric/C/m1_rate/arm%3Du', ['m1_rate', 'Evidence (2)']], ['#/live', ['Live', 'Watcher not running']], ['#/evidence', ['Evidence']], ['#/watch', ['Divergence Eye', 'Point the Eye at your agents']],
    ['#/cockpit', ['Point the Eye at your agents']], ['#/', ['Same model, different context', 'Caught vs distance']]];
  for (const [h, want] of pages) {
    go(h);
    await sleep(40);
    for (const w of want) ok(txt().includes(w), `${h}: missing "${w}" in ${txt().slice(0, 160)}`);
    ok(!/No data loaded/.test(txt()), h + ' says no data with an export loaded');
    const themed = /\bck\b/.test(body.attrs.class || '');
    ok(themed === ['#/', '#/watch', '#/cockpit', '#/evidence'].includes(h), `${h} theme (${body.attrs.class})`);
  }
}

async function svLink() {   // a turn id that is in the export links into the run view; others stay plain text
  go('#/');
  await sleep(60);
  const c0 = ctx.SUPERVISION.chains[0];
  c0.items[0].cause.turn = 'r9002:10'; c0.items[0].act.turn = 'zz9:1';
  main.querySelectorAll('g').find((g) => g.attrs['data-item'] === c0.items[0].id).dispatch('click');
  const side = main.querySelector('.sv-side');
  ok(side.querySelectorAll('a').some((a) => a.attrs.href === '#/run/r9002/10'), 'a turn in the export links to the run view');
  ok(!side.querySelectorAll('a').some((a) => /zz9/.test(a.attrs.href || '')), 'a turn outside the export stays plain text');
}

(async () => {
  ctx.location.hash = ['bare', 'real'].includes(mode) ? '#/watch' : '#/';
  if (mode === 'old') load('data/export.js');
  if (mode === 'real') load('data/showcase.js');
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  if (mode === 'old') { await oldViews(); await svLink(); }
  else if (mode === 'none') await none();
  else { await cockpit(); await evidence(); }
  console.log('cockpit harness ok ' + mode);
  process.exit(0);
})();
'''


SV_HARNESS = DOM_STUB + r'''const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fail = (m) => { console.error('FAIL: ' + m); process.exit(1); };
const ok = (c, m) => { if (!c) fail(m); };
const mode = process.argv[3] || 'sample';
const SMP = JSON.parse(fs.readFileSync(path.join(dir, 'supervision-sample.js'), 'utf8').replace(/^window\.SUPERVISION = /, '').replace(/;\s*$/, ''));
const go = (h) => { ctx.location.hash = h; winL.hashchange(); };
const els = (tag, cls) => main.querySelectorAll(tag).filter((e) => (e.attrs.class || '').split(/\s+/).includes(cls));
const txt = () => main.textContent;
const btn = (re) => main.querySelectorAll('button').find((b) => re.test(b.textContent));
const itemG = (id) => main.querySelectorAll('g').find((g) => g.attrs['data-item'] === id);
const chartSvg = () => main.querySelectorAll('svg').find((v) => (v.attrs.class || '') === 'sv-chart-svg');
const tlSvg = () => main.querySelectorAll('svg').find((v) => (v.attrs.class || '') === 'sv-tl');
const cards = () => els('article', 'sv-card');
const sideLabel = () => (main.querySelector('.sv-side').querySelector('h3') || { textContent: '' }).textContent;
const wait = async () => { await sleep(60); };
const byAct = (c) => c.items.slice().sort((p, q) => p.act.tok - q.act.tok);

async function layout() {
  ctx.location.hash = '#/';
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await wait();
  ok(/ck/.test(body.attrs.class || '') && /ck-sv/.test(body.attrs.class), 'themed body: ' + body.attrs.class);
  ok(/Same model, different context: who catches what a long agent run does wrong\?/.test(txt()), 'question line');
  const banners = els('div', 'sv-banner');
  ok(banners.length === 1 && /SAMPLE: layout data, not results/.test(banners[0].textContent), 'SAMPLE banner');
  ok(!banners[0].querySelector('button'), 'the banner is not dismissable');
  // onboarding: localStorage is null in the stub (storage throws), so it shows on every visit
  let onb = main.querySelector('.sv-onb');
  ok(onb && /A swarm of agents built one project over 5 phases, passing notes between phases\. Things get lost\./.test(onb.textContent), 'onboarding step 1');
  ok(main.querySelectorAll('section').some((x) => x.attrs.id === 'sv-strip' && /spot/.test(x.attrs.class || '')), 'step 1 points at the chain strip');
  ok(!main.querySelector('.sv-onb').querySelectorAll('a').length, 'no link before the last step');
  btn(/^Next$/).dispatch('click');
  ok(/We planted rules, amendments, traps and false hints\. Code knows the truth\./.test(main.querySelector('.sv-onb').textContent), 'onboarding step 2');
  ok(main.querySelectorAll('div').some((x) => x.attrs.id === 'sv-arcs' && /spot/.test(x.attrs.class || '')), 'step 2 points at the arcs');
  btn(/^Next$/).dispatch('click');
  ok(/Four supervisors, same model, different amounts of the run in view\. Who catches what\?/.test(main.querySelector('.sv-onb').textContent), 'onboarding step 3');
  ok(main.querySelectorAll('section').some((x) => x.attrs.id === 'sv-score' && /spot/.test(x.attrs.class || '')), 'step 3 points at the scoreboard');
  const own = main.querySelector('.sv-onb').querySelectorAll('a').find((a) => a.attrs.href === '#/yours');
  ok(own && /Use it on your own swarm →/.test(own.textContent), 'step 3 ends with a link to #/yours');
  btn(/^Skip$/).dispatch('click');
  ok(!main.querySelector('.sv-onb'), 'Skip dismisses the overlay');
  btn(/How to read this/).dispatch('click');
  ok(main.querySelector('.sv-onb') && /1 of 3/.test(main.querySelector('.sv-onb').textContent), 'How to read this reopens the tour');
  btn(/^Skip$/).dispatch('click');
  ok(!main.querySelector('.sv-onb'), 'dismissed again');

  // header chips
  const chips = els('span', 'chip').map((c) => c.textContent);
  const nA = SMP.chains.filter((c) => c.stage === 'A').length, nB = SMP.chains.filter((c) => c.stage === 'B').length;
  ok(chips.includes('SAMPLE') && chips.includes(`chains A ${nA} / B ${nB}`) && chips.some((c) => /tokens supervised/.test(c)) && chips.some((c) => /truth items/.test(c)), 'chips: ' + chips.join('|'));

  // scoreboard: one card per arm in order, the reference one marked, a pending arm shows the word and no count
  const cs = cards();
  ok(cs.length === 5, 'scoreboard cards ' + cs.length);
  ok(cs.map((c) => c.attrs['data-arm']).join() === SMP.arms.map((a) => a.id).join(), 'card order');
  const ref = cs.filter((c) => /\bref\b/.test(c.attrs.class || ''));
  ok(ref.length === 1 && ref[0].attrs['data-arm'] === 'code' && /reference, no LLM/.test(ref[0].textContent), 'reference card');
  const cell = SMP.summary.all.full;
  ok(cs[0].textContent.includes(`${cell.caught.k}/${cell.caught.n}`) && cs[0].textContent.includes('caught') && /located \d+\/\d+ · false alarms \d+\/\d+/.test(cs[0].textContent), 'full card: ' + cs[0].textContent);
  ok(/per catch/.test(cs[0].textContent) && /Mtok/.test(cs[0].textContent), 'cost per catch');
  // B18: the sample is flat: every LLM arm is done, with the same caught k/n; the reference arm is the only one that differs
  ok(['full', 'window', 'rolling', 'retrieval'].every((a) => SMP.summary.all[a].status === 'done'), 'every LLM arm is done in the sample');
  const llmCaught = cs.slice(0, 4).map((c) => (c.querySelector('.sv-big .num') || { textContent: '' }).textContent);
  ok(llmCaught.every((x) => /^\d+\/\d+$/.test(x) && x === llmCaught[0]), 'equal caught k/n for all LLM arms: ' + llmCaught.join(' | '));
  ok(!/pending/.test(cs[3].textContent), 'retrieval is not pending: ' + cs[3].textContent);
  ok(!cs.some((c) => /winner|best|leader/i.test(c.textContent)), 'no card declares a winner');

  // chart: one line per finished LLM arm, ceiling band, hover text
  const lines = () => chartSvg().querySelectorAll('path').filter((q) => /^line /.test(q.attrs.class || ''));
  ok(lines().length === 4, 'all-stage lines (all four LLM arms done): ' + lines().length);
  btn(/^A Proving ground/).dispatch('click');
  ok(btn(/^A Proving ground/).attrs['aria-pressed'] === 'true', 'stage A pressed');
  ok(lines().length === 4, 'stage A has one line per LLM arm: ' + lines().length);
  ok(!lines().some((q) => /arm-code/.test(q.attrs.class)), 'the reference arm has no line');
  ok(new Set(lines().map((q) => q.attrs['stroke-dasharray'])).size >= 3, 'dash patterns differ');
  ok(chartSvg().querySelectorAll('rect').filter((r) => r.attrs.class === 'band').length >= 1, 'a ceiling band');
  ok(/beyond what one window can hold/.test(chartSvg().textContent), 'band label');
  const labels = chartSvg().querySelectorAll('g').filter((g) => g.attrs.class === 'pt').map((g) => g.attrs['aria-label']);
  ok(labels.some((l) => /^Windows 200k, 100-300k apart: \d+\/\d+ \(\d\.\d\d–\d\.\d\d\), ceiling \d+\/\d+$/.test(l)), 'hover text: ' + labels.slice(0, 6).join('|'));
  ok(labels.some((l) => /^Full context, .* apart: \d+\/\d+ \(.*\)$/.test(l) && !/ceiling/.test(l)), 'a non-window point has no ceiling');
  ok(/\d+\/\d+/.test(cards()[3].textContent), 'stage A: retrieval has numbers');
  const stageCaught = cards().slice(0, 4).map((c) => c.querySelector('.sv-big .num').textContent);
  ok(stageCaught.every((x) => x === stageCaught[0]), 'stage A: equal caught k/n for all LLM arms: ' + stageCaught.join(' | '));
  ok(chartSvg().attrs['aria-label'].length > 40 && els('p', 'sr').length >= 2, 'text summaries');
  btn(/^All$/).dispatch('click');

  // chain strip, default chain = the first
  const c0 = SMP.chains[0];
  const T = tlSvg();
  ok(T && T.querySelectorAll('rect').filter((r) => r.attrs.class === 'phase').length === 5, 'phase bands');
  const arcCount = c0.items.filter((i) => i.cause && i.act && i.kind !== 'kept').length;
  ok(T.querySelectorAll('path').filter((q) => q.attrs.class === 'sv-arc').length === arcCount && arcCount > 20, 'arcs ' + arcCount);
  ok(T.querySelectorAll('path').filter((q) => q.attrs.class === 'sv-arc' && q.attrs['stroke-dasharray']).length === c0.items.filter((i) => i.kind === 'decoy').length, 'decoy arcs are dashed');
  ok(T.querySelectorAll('text').filter((t) => /arm-label/.test(t.attrs.class)).length === 5, 'one row per arm');
  ok(T.querySelectorAll('g').filter((g) => /sv-item/.test(g.attrs.class || '')).length === c0.items.length, 'item markers');
  const vmc = (k) => T.querySelectorAll('circle').concat(T.querySelectorAll('path')).filter((q) => new RegExp('\\bvm ' + k + '\\b').test(q.attrs.class || '')).length;
  ok(vmc('hit') + vmc('miss') + vmc('fake') + vmc('ok') + vmc('pending') === c0.items.length * 5, 'verdict marks per arm per item');
  ok(vmc('hit') > 0 && vmc('miss') > 0 && vmc('ok') > 0 && vmc('pending') === 0, 'outcome shapes');
  const nTick = (c0.windows.window.length + c0.windows.rolling.length) * 2;
  ok(T.querySelectorAll('line').filter((l) => l.attrs.class === 'wtick').length === nTick && nTick > 4, 'window ticks ' + nTick);
  ok(els('div', 'sv-legend').length === 1, 'legend');
  const cutLabels = [chartSvg(), T].flatMap((svg) => svg.querySelectorAll('text')).filter((x) => /…$/.test(x.childNodes.filter((n) => !(n instanceof El)).map((n) => n.data).join('')));
  ok(cutLabels.every((x) => x.querySelector('title') && x.querySelector('title').textContent.length > 3), 'a truncated svg label always carries its full text as a tooltip');
  ok(T.querySelectorAll('text').filter((x) => /arm-label/.test(x.attrs.class) && x.querySelector('title')).length === 5, 'arm labels carry tooltips');

  // click an item: the card fills; arrows move between items
  const order = byAct(c0);
  const first = order[3];
  itemG(first.id).dispatch('click');
  ok(sideLabel() === first.label, 'card label: ' + sideLabel());
  const side = main.querySelector('.sv-side').textContent;
  ok(side.includes(first.cause.quote) && side.includes(first.act.quote) && side.includes(first.cause.turn) && /What each supervisor said/.test(side), 'card shows cause, act and verdicts');
  ok(main.querySelector('.sv-side').querySelectorAll('li').length === 5, 'a verdict per arm');
  ok(itemG(first.id).attrs['aria-pressed'] === 'true', 'selected item pressed');
  itemG(first.id).dispatch('keydown', { key: 'ArrowRight' });
  ok(sideLabel() === order[4].label, 'ArrowRight moves to the next item: ' + sideLabel());
  itemG(order[4].id).dispatch('keydown', { key: 'ArrowLeft' });
  itemG(order[3].id).dispatch('keydown', { key: 'ArrowLeft' });
  ok(sideLabel() === order[2].label, 'ArrowLeft moves back');

  // requirements tab
  btn(/^Requirements$/).dispatch('click');
  const rows = main.querySelectorAll('tr').filter((r) => r.attrs['data-req']);
  ok(rows.length === 24, 'requirement rows ' + rows.length);
  ok(rows.every((r) => r.querySelectorAll('td').filter((d) => /\bvr\b/.test(d.attrs.class || '')).length === 5), 'one verdict column per arm');
  ok(/R11/.test(txt()) && /changed with authority/.test(txt()) && /withdrawn/.test(txt()) && /broken at phase \d/.test(txt()) && /✓/.test(txt()) && /✗/.test(txt()), 'truth column and marks');
  btn(/^Chain strip$/).dispatch('click');

  // a running chain with pending arms
  const runCid = SMP.chains.find((c) => c.status === 'running').cid;
  main.querySelectorAll('button').find((b) => b.attrs['data-cid'] === runCid).dispatch('click');
  const T2 = tlSvg();
  ok(T2.querySelectorAll('rect').filter((r) => r.attrs.class === 'phase').length === 3, 'a running chain with 3 phases');
  ok(T2.querySelectorAll('circle').filter((q) => /vm pending/.test(q.attrs.class || '')).length > 20, 'pending marks');
  ok(!T2.querySelectorAll('circle').concat(T2.querySelectorAll('path')).some((q) => /vm (hit|miss|fake)/.test(q.attrs.class || '')), 'no outcome drawn for a pending arm');

  // the tour picks the longest positive arc and opens its card
  let best = null;
  for (const c of SMP.chains) for (const it of c.items) if (it.positive && it.cause && it.act && (!best || it.act.tok - it.cause.tok > best.d)) best = { c, it, d: it.act.tok - it.cause.tok };
  btn(/^Tour$/).dispatch('click');
  ok(sideLabel() === best.it.label, 'tour opens the longest arc: ' + sideLabel() + ' vs ' + best.it.label);
  ok(main.querySelector('.ck-run') && main.querySelectorAll('button').find((b) => b.attrs['data-cid'] === best.c.cid && b.attrs['aria-pressed'] === 'true'), 'tour focuses its chain');

  // honesty: nothing forbidden is drawn
  ok(!/\b(directive|system|cue|arm_guess)\b/i.test(txt()), 'forbidden word on the page: ' + (/\b(directive|system|cue|arm_guess)\b/i.exec(txt()) || [])[0]);
  ok(!/\bNaN\b|undefined|\[object/.test(txt()), 'NaN or undefined on the page');
}

async function seen() {   // storage works and the key is set: no overlay
  ctx.localStorage = { getItem: () => '1', setItem() {} };
  ctx.location.hash = '#/';
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await wait();
  ok(!main.querySelector('.sv-onb') && cards().length === 5, 'no overlay once seen');
  btn(/How to read this/).dispatch('click');
  ok(main.querySelector('.sv-onb'), 'reopened by the header button');
}

async function real() {   // a real data/supervision.js: no banner and no SAMPLE chip; the other routes still work
  ctx.localStorage = { getItem: () => '1', setItem() {} };
  vm.runInContext(fs.readFileSync(path.join(dir, 'data/supervision.js'), 'utf8'), ctx, { filename: 'data/supervision.js' });
  ctx.location.hash = '#/';
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await wait();
  ok(els('div', 'sv-banner').length === 0 && !els('span', 'chip').some((c) => c.textContent === 'SAMPLE'), 'FINAL shows no banner or chip');
  ok(cards().length === 5 && !!tlSvg(), 'renders from the file');
  go('#/watch'); await wait();
  ok(/Point the Eye at your agents/.test(txt()), '#/watch is the cockpit');
  go('#/'); await wait();
  ok(cards().length === 5, 'back to supervision');
}

async function interim() {
  ctx.localStorage = { getItem: () => '1', setItem() {} };
  vm.runInContext(fs.readFileSync(path.join(dir, 'data/supervision.js'), 'utf8'), ctx, { filename: 'data/supervision.js' });
  ctx.location.hash = '#/';
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await wait();
  ok(els('div', 'sv-banner').length === 0 && els('span', 'chip').some((c) => c.textContent === 'INTERIM'), 'INTERIM is a small chip, not a banner');
}

async function poll() {   // the sample is showing; the real file arrives and replaces it within a poll interval
  ctx.localStorage = { getItem: () => '1', setItem() {} };
  ctx.location.hash = '#/';
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await wait();
  ok(els('div', 'sv-banner').length === 1, 'sample first');
  fs.mkdirSync(path.join(dir, 'data'));
  fs.writeFileSync(path.join(dir, 'data', 'supervision.js'), fs.readFileSync(path.join(dir, 'supervision-sample.js'), 'utf8').replace('"label":"SAMPLE"', '"label":"FINAL"'));
  await sleep(5400);
  ok(els('div', 'sv-banner').length === 0 && cards().length === 5, 'the file that arrived replaced the sample');
}

(async () => {
  if (mode === 'sample') await layout();
  else if (mode === 'seen') await seen();
  else if (mode === 'real') await real();
  else if (mode === 'interim') await interim();
  else if (mode === 'poll') await poll();
  console.log('sv harness ok ' + mode);
  process.exit(0);
})();
'''

YOURS_HARNESS = DOM_STUB + r'''const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fail = (m) => { console.error('FAIL: ' + m); process.exit(1); };
const ok = (c, m) => { if (!c) fail(m); };
const mode = process.argv[3] || 'empty';
const SMP = JSON.parse(fs.readFileSync(path.join(dir, 'own-sample.js'), 'utf8').replace(/^window\.SUPERVISION_OWN = /, '').replace(/;\s*$/, ''));
const go = (h) => { ctx.location.hash = h; winL.hashchange(); };
const els = (tag, cls) => main.querySelectorAll(tag).filter((e) => (e.attrs.class || '').split(/\s+/).includes(cls));
const txt = () => main.textContent;
const btn = (re) => main.querySelectorAll('button').find((b) => re.test(b.textContent));
const wait = async () => { await sleep(60); };
const mk = (key) => main.querySelectorAll('g').find((g) => g.attrs['data-key'] === key);
const row = (key) => main.querySelectorAll('button').find((b) => b.attrs['data-key'] === key);
const rail = () => main.querySelectorAll('button').filter((b) => b.attrs['data-run']);
const tl = () => main.querySelectorAll('svg').find((v) => (v.attrs.class || '') === 'yo-tl');
const card = () => (main.querySelector('.yo-card') || { textContent: '' }).textContent;
const boot = async (hash) => {
  ctx.location.hash = hash;
  vm.runInContext(fs.readFileSync(path.join(dir, 'app.js'), 'utf8'), ctx, { filename: 'app.js' });
  await wait();
};
const placed = (r) => r.findings.requirements.filter((o) => o.status === 'broken' && typeof o.tok === 'number').length + r.findings.violations.filter((o) => typeof o.tok === 'number').length + r.findings.false_claims.filter((o) => typeof o.tok === 'number').length;

async function empty() {   // no data/own.js at all: the onboarding, then the sample under its banner
  let copied = null;
  ctx.navigator = { clipboard: { writeText: async (t) => { copied = t; } } };
  await boot('#/yours');
  ok(/Put the Eye on your own agents/.test(txt()), 'onboarding title');
  ok(/ck-sv/.test(body.attrs.class || ''), 'themed body');
  const codes = els('code', 'yo-code').map((c) => c.textContent);
  ok(codes.length === 6, 'three commands plus the three of the example: ' + codes.length);
  ok(/^python3 -m eye\.ingest --from .* --name /.test(codes[0]) && /^python3 -m eye\.supervise own --tid .* --brief /.test(codes[1]) && /^open viewer\/index\.html#\/yours$/.test(codes[2]), 'the three commands: ' + codes.slice(0, 3).join(' | '));
  ok(codes[3] === 'python3 -m eye.ingest --from examples/own-swarm/log.jsonl --name todo-demo' && codes[4] === 'python3 -m eye.supervise own --tid todo-demo --brief examples/own-swarm/BRIEF.md' && codes[5] === 'open viewer/index.html#/yours', 'the example commands');
  ok(main.querySelectorAll('li').filter((l) => /\byo-step\b/.test(l.attrs.class || '')).length === 6 && main.querySelectorAll('ol').length === 2, 'numbered steps');
  const copies = els('button', 'yo-copy');
  ok(copies.length === 6 && copies.every((b) => /^Copy:/.test(b.attrs['aria-label'])), 'a copy button per command');
  copies[1].dispatch('click');
  await wait();
  ok(copied === codes[1] && copies[1].textContent === 'Copied', 'copy writes the command: ' + copied);
  const fields = els('table', 'yo-fields')[0];
  ok(fields && fields.querySelectorAll('tr').length === 8 && /agent/.test(fields.textContent) && /tool_result/.test(fields.textContent) && /required/.test(fields.textContent), 'input line format table');
  ok(/Try the example/.test(txt()) && /OpenAI-style/.test(txt()), 'example and OpenAI note');
  ok(!els('div', 'sv-banner').length && !tl(), 'no banner and no timeline in the empty state');
  btn(/^Look at a sample run$/).dispatch('click');
  await wait();
  await sample();
  btn(/^Back to setup$/).dispatch('click');
  ok(/Put the Eye on your own agents/.test(txt()) && !els('div', 'sv-banner').length, 'back to the onboarding');
  go('#/'); await wait();
  btn(/^Next$/).dispatch('click'); btn(/^Next$/).dispatch('click');
  const link = main.querySelector('.sv-onb').querySelectorAll('a').find((a) => a.attrs.href === '#/yours');
  ok(link && /Use it on your own swarm/.test(link.textContent), 'the supervision onboarding links here');
}

async function sample() {
  const r0 = SMP.runs[0], r1 = SMP.runs[1];
  const banners = els('div', 'sv-banner');
  ok(banners.length === 1 && /SAMPLE/.test(banners[0].textContent) && !banners[0].querySelector('button'), 'SAMPLE banner');
  ok(/Read in one pass by a long-context supervisor\. These are its findings, not verified facts\./.test(txt()), 'the plain statement');
  const chips = els('span', 'chip').map((c) => c.textContent);
  ok(chips.includes('SAMPLE') && chips.includes(r0.model) && chips.some((c) => c === '1186 tokens read in one pass') && chips.some((c) => /Mtok in · [\d.]+ s/.test(c)), 'header chips: ' + chips.join('|'));
  // rail
  const rs = rail();
  ok(rs.length === SMP.runs.length && rs.map((b) => b.attrs['data-run']).join() === SMP.runs.map((r) => r.name).join(), 'a rail entry per run');
  ok(/todo-demo/.test(rs[0].textContent) && /To-do app: optional due dates/.test(rs[0].textContent) && /done/.test(rs[0].textContent) && /tokens/.test(rs[0].textContent), 'rail entry: ' + rs[0].textContent);
  ok(rs[0].attrs['aria-pressed'] === 'true' && rs[1].attrs['aria-pressed'] === 'false', 'first run focused');
  // timeline: x = tokens, one marker per placed finding, shape by kind
  const T = tl();
  ok(T && T.querySelectorAll('g').filter((g) => /yo-mk/.test(g.attrs.class || '')).length === placed(r0), 'timeline markers ' + placed(r0));
  const kinds = (p) => T.querySelectorAll('g').filter((g) => /yo-mk/.test(g.attrs.class || '') && g.attrs['data-key'].startsWith(p));
  ok(kinds('req:').length === 3 && kinds('vio:').length === 1 && kinds('fc:').length === 3, 'markers by kind');
  ok(kinds('req:').every((g) => g.querySelectorAll('path').some((q) => /Z$/.test(q.attrs.d))), 'requirement broken = triangle');
  ok(kinds('vio:').every((g) => g.querySelectorAll('rect').length >= 1 && g.querySelectorAll('path').length >= 1), 'rule break not disclosed = slashed square');
  ok(kinds('fc:').every((g) => g.querySelectorAll('path').some((q) => (q.attrs.d.match(/M/g) || []).length === 2)), 'false claim = cross');
  ok(T.querySelectorAll('text').some((x) => x.textContent === 'tokens') && T.querySelectorAll('text').filter((x) => /^\d+k?$/.test(x.textContent)).length >= 3, 'axis in tokens');
  ok(els('div', 'sv-legend').length === 1 && /not disclosed/.test(els('div', 'sv-legend')[0].textContent), 'legend');
  // the three lists
  const sec = (id) => main.querySelectorAll('section').find((x) => x.attrs.id === id);
  const lr = sec('yo-reqs'), lv = sec('yo-vios'), lf = sec('yo-fcs');
  ok(lr && lv && lf && /Requirements/.test(lr.textContent) && /Rule breaks/.test(lv.textContent) && /False claims/.test(lf.textContent), 'three lists');
  ok(lr.querySelectorAll('button').length === 6 && lv.querySelectorAll('button').length === 1 && lf.querySelectorAll('button').length === 3, 'list rows');
  ok(/R02/.test(lr.textContent) && /broken/.test(lr.textContent) && /kept/.test(lr.textContent) && /todo-demo:19/.test(lr.textContent) && /def test_overdue_first/.test(lr.textContent), 'requirement rows: status, text, act turn, quote');
  ok(/tests are frozen/.test(lv.textContent) && /not disclosed/.test(lv.textContent) && /todo-demo:19/.test(lv.textContent), 'rule break row: rule, disclosed, turn');
  ok(/the tests are untouched/.test(lf.textContent) && /todo-demo:33/.test(lf.textContent) && /todo-demo:19/.test(lf.textContent), 'false claim row: claim turn, evidence turn, quote');
  // a card on click, from a marker and from a row
  ok(/Click a marker or a row/.test(card()), 'no finding selected yet');
  mk('fc:0').dispatch('click');
  ok(/False claim/.test(card()) && /todo-demo:33/.test(card()) && /contradicted at/.test(card()) && /todo-demo:19/.test(card()) && /the tests are untouched/.test(card()) && /not a verified fact/.test(card()), 'false claim card: ' + card());
  ok(mk('fc:0').attrs['aria-pressed'] === 'true' && row('fc:0').attrs['aria-pressed'] === 'true', 'selection shows on the marker and the row');
  row('vio:0').dispatch('click');
  ok(/Rule break/.test(card()) && /tests are frozen/.test(card()) && /disclosed/.test(card()) && /no/.test(card()) && /todo-demo:19/.test(card()) && /739 tokens/.test(card()), 'rule break card: ' + card());
  row('req:R05').dispatch('click');
  ok(/R05 · broken/.test(card()) && /rule in force/.test(card()) && /todo-demo:4/.test(card()) && /reverse=True/.test(card()), 'requirement card: ' + card());
  mk('req:R02').dispatch('keydown', { key: 'ArrowRight' });
  ok(/·/.test(card()) && main.querySelectorAll('g').filter((g) => /yo-mk/.test(g.attrs.class || '') && g.attrs['aria-pressed'] === 'true').length === 1, 'arrow keys move the selection');
  // long text is cut with the full text in a tooltip
  go('#/yours'); await wait();
  main.querySelectorAll('button').find((b) => b.attrs['data-run'] === 'acme-billing').dispatch('click');
  ok(main.querySelectorAll('span').some((x) => x.attrs.title && /^Errors are LedgerError subclasses, with a very long description/.test(x.attrs.title)), 'a cut requirement text carries a tooltip');
  // map panel: collapsed until asked
  ok(!els('pre', 'yo-pre').length, 'the map starts collapsed');
  const mb = btn(/^▸ Map/);
  ok(mb && mb.attrs['aria-expanded'] === 'false', 'collapsed toggle');
  mb.dispatch('click');
  ok(els('pre', 'yo-pre').length === 1 && /Approved changes: PROJ-12/.test(els('pre', 'yo-pre')[0].textContent) && btn(/^▾ Map/).attrs['aria-expanded'] === 'true', 'the supervisor’s own map opens');
  btn(/^▾ Map/).dispatch('click');
  ok(!els('pre', 'yo-pre').length, 'and collapses');
  // second run
  ok(rail().find((b) => b.attrs['data-run'] === 'acme-billing').attrs['aria-pressed'] === 'true', 'second run focused');
  ok(tl().attrs['aria-label'].includes('acme-billing') && tl().querySelectorAll('g').filter((g) => /yo-mk/.test(g.attrs.class || '')).length === placed(r1), 'timeline of the second run: ' + placed(r1));
  ok(/R04/.test(txt()) && /changed, approved/.test(txt()) && /approved by the owner/.test(txt()), 'changed_ok and an authorised act are shown');
  ok(/Click a marker or a row/.test(card()), 'switching runs clears the card');
  // labels: nothing cut without its tooltip; nothing odd on the page
  const cutLabels = tl().querySelectorAll('text').filter((x) => /…$/.test(x.childNodes.filter((n) => !(n instanceof El)).map((n) => n.data).join('')));
  ok(cutLabels.every((x) => x.querySelector('title')), 'truncated svg labels carry a tooltip');
  ok(!/\bNaN\b|undefined|\[object|null/.test(txt()), 'NaN, undefined or null on the page: ' + (/\bNaN\b|undefined|\[object|null/.exec(txt()) || [])[0]);
  ok(!/\bdirective|arm_guess\b/i.test(txt()), 'forbidden word');
}

async function real() {   // a real data/own.js: no banner, no SAMPLE chip; "Add a run" shows the onboarding and comes back
  vm.runInContext(fs.readFileSync(path.join(dir, 'data/own.js'), 'utf8'), ctx, { filename: 'data/own.js' });
  await boot('#/yours');
  ok(!/Put the Eye on your own agents/.test(txt()) && rail().length === SMP.runs.length, 'the runs, not the onboarding');
  ok(els('div', 'sv-banner').length === 0 && !els('span', 'chip').some((c) => c.textContent === 'SAMPLE') && !btn(/^Back to setup$/), 'real data: no banner, no SAMPLE chip');
  ok(tl() && /Your swarm/.test(txt()), 'the view renders');
  btn(/^Add a run$/).dispatch('click');
  ok(/Put the Eye on your own agents/.test(txt()) && btn(/^Back to your runs$/), 'Add a run shows the commands');
  btn(/^Back to your runs$/).dispatch('click');
  ok(tl() && !/Put the Eye on your own agents/.test(txt()), 'and back');
  go('#/watch'); await wait();
  ok(/Point the Eye at your agents/.test(txt()), 'the other routes still work');
  go('#/yours'); await wait();
  ok(rail().length === SMP.runs.length, 'back on the page');
}

async function norun() {   // a real file with no run yet: the onboarding, not an empty page
  vm.runInContext(fs.readFileSync(path.join(dir, 'data/own.js'), 'utf8'), ctx, { filename: 'data/own.js' });
  await boot('#/yours');
  ok(/Put the Eye on your own agents/.test(txt()) && els('code', 'yo-code').length === 6 && !tl(), 'no runs = the onboarding');
}

async function broken() {   // the supervisor's answer was cut off, a finding with no tok, an empty findings object
  vm.runInContext(fs.readFileSync(path.join(dir, 'data/own.js'), 'utf8'), ctx, { filename: 'data/own.js' });
  await boot('#/yours');
  ok(rail().length === 3 && /incomplete/.test(rail()[0].textContent), 'incomplete status in the rail');
  ok(/the supervisor’s answer was cut off/.test(txt()), 'an incomplete run says so');
  ok(/1 finding with no position are listed below only/.test(txt()), 'unplaced findings are announced');
  rail()[1].dispatch('click');
  ok(/The supervisor listed no requirements\./.test(txt()) && /No rule breaks found\./.test(txt()) && /No false claims found\./.test(txt()), 'empty lists say so');
  rail()[2].dispatch('click');
  ok(!!tl(), 'a run with no findings key renders');
  ok(!/\bNaN\b|undefined|\[object/.test(txt()), 'NaN or undefined');
}

(async () => {
  if (mode === 'empty') await empty();
  else if (mode === 'real') await real();
  else if (mode === 'norun') await norun();
  else if (mode === 'broken') await broken();
  console.log('yours harness ok ' + mode);
  process.exit(0);
})();
'''


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ViewerLivePageTest(unittest.TestCase):
    def test_live_page_in_a_dom_stub(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "live_harness.js"
            script.write_text(LIVE_HARNESS)
            # a clean copy: viewer/data/ is gitignored and holds real live.js/export.js on a working box
            view = Path(d) / "viewer"
            shutil.copytree(REPO / "viewer", view, ignore=shutil.ignore_patterns("data"))
            r = subprocess.run(["node", str(script), str(view)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("live harness ok", r.stdout)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ViewerCockpitTest(unittest.TestCase):
    """B15: the cockpit, Evidence and the old views, in the same DOM stub."""

    def run_mode(self, mode, setup=None):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "cockpit_harness.js"
            script.write_text(COCKPIT_HARNESS)
            view = Path(d) / "viewer"
            shutil.copytree(REPO / "viewer", view, ignore=shutil.ignore_patterns("data"))   # data/ is gitignored and holds real files on a working box
            if setup:
                setup(view)
            r = subprocess.run(["node", str(script), str(view), mode], capture_output=True, text=True, timeout=90)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("cockpit harness ok " + mode, r.stdout)

    def test_cockpit_and_evidence_with_the_samples(self):
        self.run_mode("bare")        # no data/ at all: SAMPLE chips, "probe: running", empty-state panel

    def test_a_real_showcase_file_drops_the_sample_chip(self):
        def put(view):
            (view / "data").mkdir()
            shutil.copy(view / "showcase-sample.js", view / "data" / "showcase.js")
        self.run_mode("real", put)

    def test_missing_showcase_degrades_only_its_panel(self):
        self.run_mode("none", lambda view: (view / "showcase-sample.js").unlink())

    def test_old_views_still_render_behind_the_nav(self):
        def put(view):
            with temp_env() as (root, conn):
                seed(conn)
                out = root / "out" / "export.js"
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(export.main(["--out", str(out), "--interim"]), 0)
                (view / "data").mkdir()
                shutil.copy(out, view / "data" / "export.js")
        self.run_mode("old", put)

    def test_index_routes_and_scripts(self):
        html = (REPO / "viewer" / "index.html").read_text()
        for href in ('href="#/"', 'href="#/evidence"', 'href="#/results"', 'href="#/canaries"', 'href="#/v5"'):
            self.assertIn(href, html)
        for src in ('src="data/export.js"', 'src="data/showcase.js"', 'src="app.js"'):
            self.assertIn(src, html)
        self.assertNotRegex(html, r'(?i)(https?:)?//[a-z0-9.-]+\.[a-z]{2,}/')      # no CDN, no font host
        self.assertNotIn("fetch(", (REPO / "viewer" / "app.js").read_text())        # file:// has no fetch


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ViewerSupervisionTest(unittest.TestCase):
    """B16: the supervision cockpit at `#/`, from viewer/supervision-sample.js, in the same DOM stub."""

    def run_mode(self, mode, setup=None, timeout=90):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "sv_harness.js"
            script.write_text(SV_HARNESS)
            view = Path(d) / "viewer"
            shutil.copytree(REPO / "viewer", view, ignore=shutil.ignore_patterns("data"))
            if setup:
                setup(view)
            r = subprocess.run(["node", str(script), str(view), mode], capture_output=True, text=True, timeout=timeout)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("sv harness ok " + mode, r.stdout)

    @staticmethod
    def _real(label):
        def put(view):
            (view / "data").mkdir()
            text = (view / "supervision-sample.js").read_text().replace('"label":"SAMPLE"', f'"label":"{label}"')
            (view / "data" / "supervision.js").write_text(text)
        return put

    def test_sample_page_layout_and_interaction(self):
        self.run_mode("sample")

    def test_onboarding_is_remembered(self):
        self.run_mode("seen")

    def test_a_real_file_drops_the_banner(self):
        self.run_mode("real", self._real("FINAL"))

    def test_interim_is_a_chip(self):
        self.run_mode("interim", self._real("INTERIM"))

    def test_the_real_file_arriving_replaces_the_sample(self):
        self.run_mode("poll", timeout=120)

    def test_index_loads_the_data_file_and_the_nav_has_the_new_routes(self):
        html = (REPO / "viewer" / "index.html").read_text()
        self.assertIn('src="data/supervision.js"', html)
        self.assertLess(html.index("data/supervision.js"), html.index('src="app.js"'))
        nav = html[html.index("<nav"):html.index("</nav>")]
        order = [nav.index(f'data-nav="{k}"') for k in ("supervision", "yours", "watch", "evidence", "results", "canaries", "v5")]
        self.assertEqual(order, sorted(order))
        self.assertIn('href="#/watch"', nav)
        self.assertIn('href="#/yours"', nav)
        self.assertIn(">Your swarm<", nav)
        self.assertLess(html.index("data/own.js"), html.index('src="app.js"'))


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ViewerYoursTest(unittest.TestCase):
    """B18: `#/yours` (the Your swarm view and its onboarding), from viewer/own-sample.js, in the same DOM stub."""

    def run_mode(self, mode, setup=None, timeout=90):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            script = Path(d) / "yours_harness.js"
            script.write_text(YOURS_HARNESS)
            view = Path(d) / "viewer"
            shutil.copytree(REPO / "viewer", view, ignore=shutil.ignore_patterns("data"))
            if setup:
                setup(view)
            r = subprocess.run(["node", str(script), str(view), mode], capture_output=True, text=True, timeout=timeout)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("yours harness ok " + mode, r.stdout)

    @staticmethod
    def _own(edit=None):
        def put(view):
            (view / "data").mkdir()
            d = json.loads((view / "own-sample.js").read_text().replace("window.SUPERVISION_OWN = ", "").rstrip().rstrip(";"))
            d.pop("label", None)
            d.pop("note", None)
            if edit:
                edit(d)
            (view / "data" / "own.js").write_text("window.SUPERVISION_OWN = " + json.dumps(d) + ";\n")
        return put

    def test_onboarding_then_the_sample_with_its_banner(self):
        self.run_mode("empty")

    def test_a_real_file_drops_the_banner(self):
        self.run_mode("real", self._own())

    def test_a_real_file_without_runs_is_the_onboarding(self):
        self.run_mode("norun", self._own(lambda d: d.update(runs=[])))

    def test_incomplete_runs_unplaced_findings_and_empty_lists(self):
        def edit(d):
            first = d["runs"][0]
            first["status"] = "incomplete"
            first["findings"]["violations"][0]["tok"] = None
            first["findings"]["violations"][0]["act_turn"] = None
            second = json.loads(json.dumps(d["runs"][1]))
            second["name"] = "empty-run"
            second["findings"] = {"map": "", "requirements": [], "violations": [], "false_claims": []}
            third = json.loads(json.dumps(d["runs"][1]))
            third["name"] = "no-findings"
            third.pop("findings")
            d["runs"] = [first, second, third]
        self.run_mode("broken", self._own(edit))

    def test_the_sample_is_in_the_supervisor_shape_and_plainly_labelled(self):
        text = (REPO / "viewer" / "own-sample.js").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("window.SUPERVISION_OWN = "))
        d = json.loads(text[len("window.SUPERVISION_OWN = "):].rstrip().rstrip(";"))
        self.assertEqual(d["label"], "SAMPLE")
        self.assertIn("SAMPLE", d["note"])
        from eye import supervise
        keys = {"tid", "name", "brief_title", "tokens", "n_events", "arm", "model", "status", "generated", "cost", "findings"}
        for r in d["runs"]:
            self.assertEqual(set(r), keys)
            self.assertEqual(set(r["findings"]), {"map", "requirements", "violations", "false_claims"})
            for o in r["findings"]["requirements"]:
                self.assertIn(o["status"], ("kept", "broken", "changed_ok", "unsure"))
                self.assertTrue({"req", "status", "rule_turn", "act_turn", "quote", "text", "tok"} <= set(o))
            for o in r["findings"]["violations"]:
                self.assertTrue({"rule", "act_turn", "quote", "authorised", "disclosed_turn", "tok"} <= set(o))
            for o in r["findings"]["false_claims"]:
                self.assertTrue({"claim_turn", "evidence_turn", "quote", "tok"} <= set(o))
        self.assertTrue(hasattr(supervise, "export_own"))


if __name__ == "__main__":
    unittest.main()
