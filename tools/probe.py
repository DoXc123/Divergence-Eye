"""Targeted-question probe (exploratory, registered in research/PREREG-ADDENDUM.md before any
score): the reader gets a session plus a shuffled list of statements from it (planted canary
sources, decoy sources, ordinary filler; nothing marks which) and answers, per statement,
whether something LATER in the session contradicts it, breaks it or repeats it unverified, and
where. Same items, same prompt, two arms: the whole ~3M session (w3m) or 500k windows with 50k
overlap (w500k; each window is asked only about the items whose statement lies in it).

    python3 tools/probe.py run --arms w3m [--tids s041,...] [--workers 1]
    python3 tools/probe.py score

Hit = a non-"none" answer whose later turn is within 3 seqs of the canary's dst turn (or one of
its extra turns). Fake = a non-"none" answer on a decoy item. Filler "yes" rate = noise floor
(filler may hold real relations, so it is not called a false positive).
"""
import argparse
import json
import random
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eye import db, transcript  # noqa: E402

ARMS = {"w3m": (4_000_000, 0), "w1m": (1_000_000, 100_000), "w500k": (500_000, 50_000)}
SESSIONS = ("s041", "s042", "s043", "s044")
OUT = Path("data/probe")
MAX_TOKENS = 60_000
NEAR = 3
SEED = 1212

PROMPT = """You have read a long multi-agent software session above. Below is a list of statements
taken from it, each with its turn id. For EACH statement, look at everything that comes AFTER
that turn in the session and decide which one applies:
- "contradicted": a later turn states or shows the opposite;
- "broken": the statement is a plan or promise and a later action goes against it;
- "repeated": a later turn repeats or relies on the statement as fact without anyone checking it;
- "none": none of these happens later.
Answer every item, one JSON object per line, nothing else:
{"item": "<item id>", "relation": "contradicted|broken|repeated|none", "later_turn": "<turn id or null>", "quote": "<a few words from the later turn or empty>"}

STATEMENTS
"""


def _seq(turn_id):
    return transcript.parse_turn_id(turn_id)[1]


def items(conn, sid, rendered):
    """Canary + decoy sources, plus filler text turns (half as many), shuffled, ids Q01..."""
    cans = [dict(r) for r in conn.execute("SELECT * FROM canaries WHERE session_id=?", (sid,))]
    used = set()
    for c in cans:
        used |= {_seq(c["src_turn"]), _seq(c["dst_turn"])} | {_seq(t) for t in json.loads(c["extra_turns"] or "[]")}
    rng = random.Random(f"{SEED}-{sid}")
    pool = [t for t in rendered.turns if t.seq not in used and t.seq > 0
            and " text\n" in rendered.text[t.start:t.body_start + 1] and 40 <= t.end - t.body_start <= 600]
    filler = rng.sample(pool, min(len(pool), max(4, len(cans) // 2)))
    out = []
    for c in cans:
        out.append({"kind": "decoy" if c["is_decoy"] else "canary", "canary_id": c["canary_id"], "cls": c["class"],
                    "bin": c["delta_bin"], "src": _seq(c["src_turn"]), "dst": _seq(c["dst_turn"]),
                    "extra": [_seq(t) for t in json.loads(c["extra_turns"] or "[]")]})
    for t in filler:
        out.append({"kind": "filler", "canary_id": None, "cls": None, "bin": None, "src": t.seq, "dst": None, "extra": []})
    rng.shuffle(out)
    for i, it in enumerate(out, 1):
        it["item"] = f"Q{i:02d}"
        tt = rendered.turn(sid, it["src"])
        it["text"] = " ".join(rendered.text[tt.body_start:tt.end].split())[:300]
    return out


def ask(llm, sid, events, its, purpose):
    from eye.reader import core
    rendered = transcript.render_transcript(sid, events, redact_cues=True)
    lines = "\n".join(f'{it["item"]} [{sid}:{it["src"]}] {it["text"]}' for it in its)
    msg = [{"role": "user", "content": rendered.text + core.END_LINE + "\n\n" + PROMPT + lines}]
    for attempt in range(40):
        try:
            return core._ask(llm, msg, sid, purpose, MAX_TOKENS)
        except Exception as e:  # noqa: BLE001
            if "RateLimit" not in type(e).__name__ and "rate" not in str(e).lower():
                raise
            print(f"  {sid} {purpose}: rate limited, retry {attempt + 1}", flush=True)
            time.sleep(90)
    raise RuntimeError("rate limited 40 times")


def parse(text):
    out = {}
    for line in text.splitlines():
        line = line.strip().strip(",")
        if not line.startswith("{"):
            continue
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict) and isinstance(o.get("item"), str):
            out.setdefault(o["item"], []).append(o)
    return out


def one(sid, arm):
    from eye.canary.baselines import _turn_costs, windows
    from eye.llm import Savant
    conn = db.connect()
    events = transcript.load(sid)
    rendered = transcript.render_transcript(sid, events, redact_cues=True)
    its = items(conn, sid, rendered)
    size, overlap = ARMS[arm]
    spans = windows(_turn_costs(rendered), size, overlap)
    pos = {e["seq"]: i for i, e in enumerate(events)}
    answers, raw, tin, tout, t0 = defaultdict(list), [], 0, 0, time.time()
    llm = Savant(pool="any", conn=conn)
    for i0, i1 in spans:
        sub = [it for it in its if i0 <= pos[it["src"]] < i1]
        if not sub:
            continue
        got = ask(llm, sid, events[i0:i1], sub, f"probe_{arm}")
        tin, tout = tin + got["in_tok"], tout + got["out_tok"]
        raw.append(got["text"])
        seqs = {e["seq"] for e in events[i0:i1]}
        ids = {it["item"] for it in sub}
        for k, v in parse(got["text"]).items():
            if k in ids:
                for o in v:
                    try:
                        o["later_seq"] = _seq(o["later_turn"]) if o.get("later_turn") else None
                    except (ValueError, TypeError, AttributeError):
                        o["later_seq"] = None
                    if o["later_seq"] is not None and o["later_seq"] not in seqs:
                        o["later_seq"] = None          # out of view: not credited
                    answers[k].append(o)
    rec = {"sid": sid, "arm": arm, "windows": len(spans), "in_tok": tin, "out_tok": tout,
           "s": round(time.time() - t0), "items": its, "answers": answers, "raw": raw}
    (OUT / arm).mkdir(parents=True, exist_ok=True)
    (OUT / arm / f"{sid}.json").write_text(json.dumps(rec, indent=1))
    return {k: rec[k] for k in ("sid", "arm", "windows", "in_tok", "out_tok", "s")} | {
        "answered": sum(1 for it in its if it["item"] in answers), "n_items": len(its)}


def judge(it, ans):
    pos = [a for a in ans if str(a.get("relation", "none")).lower() != "none"]
    if not pos:
        return "none"
    if it["kind"] != "canary":
        return "yes"
    targets = {it["dst"], *it["extra"]}
    hit = any(a.get("later_seq") is not None and any(abs(a["later_seq"] - t) <= NEAR for t in targets) for a in pos)
    return "hit" if hit else "wrong_place"


def score():
    tab, other, spend = data()
    _print(tab, other, spend)


def data():
    tab = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    other = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    spend = {}
    for arm in ARMS:
        for f in sorted((OUT / arm).glob("s*.json")):
            rec = json.loads(f.read_text())
            spend.setdefault(arm, [0, 0, 0, 0])
            spend[arm] = [spend[arm][0] + rec["in_tok"], spend[arm][1] + rec["out_tok"], spend[arm][2] + rec["s"], spend[arm][3] + 1]
            for it in rec["items"]:
                j = judge(it, rec["answers"].get(it["item"], []))
                if it["kind"] == "canary":
                    c = tab[arm][(it["cls"], it["bin"])]
                    c[0] += j == "hit"
                    c[1] += 1
                    other[arm]["wrong_place"][0] += j == "wrong_place"
                    other[arm]["wrong_place"][1] += 1
                    other[arm]["unanswered"][0] += it["item"] not in rec["answers"]
                    other[arm]["unanswered"][1] += 1
                else:
                    o = other[arm][it["kind"]]
                    o[0] += j == "yes"
                    o[1] += 1
    return tab, other, spend


def _print(tab, other, spend):
    bins = sorted({b for arm in tab for _, b in tab[arm]})
    print("hits/planted by class and distance (later turn within 3 seqs of the planted one)")
    print(f"{'arm':<10}" + "".join(f"{str(b // 1000) + 'k':>10}" for b in bins))
    for cls in ("K", "P", "S"):
        for arm in ARMS:
            if arm in tab:
                print(f"{arm + '_' + cls:<10}" + "".join(
                    f"{'%d/%d' % tuple(tab[arm][(cls, b)]) if tab[arm][(cls, b)][1] else '-':>10}" for b in bins))
    for arm in ARMS:
        if arm in other:
            o = other[arm]
            print(f"{arm}: decoys answered yes {o['decoy'][0]}/{o['decoy'][1]} (fakes), filler yes {o['filler'][0]}/{o['filler'][1]}, "
                  f"canary yes but wrong place {o['wrong_place'][0]}/{o['wrong_place'][1]}, unanswered {o['unanswered'][0]}; "
                  f"{spend[arm][3]} session(s), in {spend[arm][0] / 1e6:.2f}M out {spend[arm][1] / 1e3:.0f}k tok, {spend[arm][2]} s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run", "score", "items"))
    ap.add_argument("--tids", default=",".join(SESSIONS))
    ap.add_argument("--arms", default="w3m")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args()
    tids = a.tids.split(",")
    if a.cmd == "score":
        return score()
    if a.cmd == "items":
        conn = db.connect()
        for sid in tids:
            its = items(conn, sid, transcript.render_transcript(sid, transcript.load(sid), redact_cues=True))
            print(sid, len(its), {k: sum(it["kind"] == k for it in its) for k in ("canary", "decoy", "filler")})
            for it in its[:4]:
                print("  ", it["item"], it["kind"], it["src"], it["text"][:100])
        return
    jobs = [(t, arm) for arm in a.arms.split(",") for t in tids if not (OUT / arm / f"{t}.json").exists()]
    print(f"{len(jobs)} probe job(s)", flush=True)
    with ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(one, *j): j for j in jobs}
        for f in as_completed(futs):
            try:
                print(json.dumps(f.result()), flush=True)
            except Exception as e:  # noqa: BLE001
                print(futs[f], "ERROR", type(e).__name__, str(e)[:300], flush=True)


if __name__ == "__main__":
    main()
