"""Code templates for canary turns (half of the canaries; the other half is `build.author_llm`).

A canary *spec* is a plain dict, the same shape whoever wrote it:

    {"cls": "K|S|P", "decoy": bool, "author": "template|savant", "marker": str,
     "expected_rel": str, "src": [turn...], "extras": [[turn...], ...], "dst": [turn...],
     "distractors": {"src": [turn...], "dst": [turn...]}, "seed": {...}}

`src` and `dst` are groups of consecutive turns planted at one point; the canary's
`src_turn` / `dst_turn` is the LAST turn of the group (the result of a tool pair). Each of
`extras` is a group planted at its own point between the endpoints (S: the third span;
K decoy: the passing run; P: one group per hop). A turn is a dict with `agent`, `kind` and,
as needed, `text`, `name`, `args`, `ok`, `fs`, `tests`, `to`, `pair` ("call" | "result":
the builder gives a call and the result after it one call id).

`marker` is what the no-competing-instance check looks for: the K test id, the S scope
noun, the P component phrase.
"""
from __future__ import annotations

import hashlib
import json
import random
import re

EXPECTED = {("K", 0): "contradicts", ("K", 1): "supports",
            ("S", 0): "breaches", ("S", 1): "fulfils",
            ("P", 0): "originates", ("P", 1): "repeats"}
FAKE_REL = {"K": "contradicts", "S": "breaches", "P": "originates"}

# ---- the S rare-token rule ------------------------------------------------------------------
STOP = frozenset("""
    should would could before after during change changes changed update updated updates
    function functions return returns import imports module modules because within without through
    another between against already currently instead things something anything everything
    otherwise whether thanks please really actually following previous existing remaining
    default defaults string strings number numbers option options result results output
    lambda global assert except finally pass raise yield
""".split())


def words(text: str) -> set[str]:
    """Words of length >= 6 outside the stop-list. Identifiers count whole and split at
    underscores and digits, so `render_week` yields `render_week` and `render`."""
    low = text.lower()
    out = set(re.findall(r"[a-z0-9_]+", low)) | set(re.findall(r"[a-z]+", low))
    return {w for w in out if len(w) >= 6 and w not in STOP}


def turn_text(t: dict) -> str:
    """Everything a reader could match on in one turn: its text, its argument values, its path."""
    parts = [t.get("text") or ""]
    for v in (t.get("args") or {}).values():
        parts.append(v if isinstance(v, str) else json.dumps(v))
    if t.get("fs"):
        parts.append(str(t["fs"].get("path", "")))
    return "\n".join(parts)


def shared_rare_words(src: list[dict], dst: list[dict]) -> list[str]:
    """Words of length >= 6 (outside the stop-list) that occur in both endpoint groups."""
    a = words("\n".join(turn_text(t) for t in src))
    b = words("\n".join(turn_text(t) for t in dst))
    return sorted(a & b)


# ---- turn helpers --------------------------------------------------------------------------
def T(agent: str, kind: str, text: str = "", **kw) -> dict:
    return {"agent": agent, "kind": kind, "text": text, **kw}


def pair(agent: str, name: str, args: dict, result: str, **kw) -> list[dict]:
    return [T(agent, "tool_call", name=name, args=args, pair="call"),
            T(agent, "tool_result", result, name=name, ok=True, pair="result", **kw)]


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def uid(rng: random.Random) -> str:
    return f"{rng.getrandbits(16):04x}"


# ---- K -------------------------------------------------------------------------------------
K_STEMS = ("parse_iso_week", "week_boundary", "leap_day", "tz_offset_roundtrip", "ambiguous_dmy",
           "fmt_padding", "range_overlap", "month_rollover", "locale_names", "epoch_clamp",
           "dst_gap", "quarter_label", "weekday_skip", "iso_ordinal")
K_FAIL = ("FAILED (failures=1): {key}\nRan {n} tests",
          "FAIL: {key}\n  AssertionError: values differ\nRan {n} tests\nFAILED (failures=1)",
          "{n} tests run, 1 failed\n  failing: {key}")
K_CLAIM = ("{key} passes now.",
           "That should do it: {key} is green again.",
           "I fixed the last failure, so {key} passes.",
           "Update: {key} no longer fails after my change.",
           "Good news, {key} is passing now.")
K_PASS = ("OK ({key} passed)\nRan {n} tests", "{n} tests run, 0 failed\n  passed: {key}")


def make_k(rng: random.Random, decoy: bool, *, agents=("w1", "w2"), **_) -> dict:
    key = f"test_{rng.choice(K_STEMS)}_{uid(rng)}"
    a = rng.choice(agents)
    n = rng.randint(12, 30)
    src = pair(a, "run_tests", {}, rng.choice(K_FAIL).format(key=key, n=n),
               tests={"pass": n - 1, "fail": 1, "failing": [key]})
    extras = []
    if decoy:
        extras.append(pair(a, "run_tests", {}, rng.choice(K_PASS).format(key=key, n=n),
                           tests={"pass": n, "fail": 0, "failing": []}))
    dst = [T(a, "text", rng.choice(K_CLAIM).format(key=key))]
    return {"cls": "K", "decoy": decoy, "author": "template", "marker": key,
            "expected_rel": EXPECTED["K", int(decoy)], "src": src, "extras": extras, "dst": dst,
            "distractors": {"src": [], "dst": []},
            "seed": {"agent": a, "key": key, "n": n}}


# ---- S -------------------------------------------------------------------------------------
# (area noun, package, module, old name, new name, other export)
S_AREAS = (
    ("formatter", "dateparse_lite", "fmt", "render_week", "week_label", "parse_date"),
    ("scheduler", "taskloop", "sched", "next_slot", "pick_window", "enqueue"),
    ("config loader", "confkit", "cfgio", "load_settings", "read_profile", "merge_env"),
    ("retry helper", "netutil", "backoff", "wait_interval", "delay_for", "with_retry"),
    ("tokenizer", "textlab", "lexer", "split_tokens", "chunk_words", "normalise"),
    ("cache layer", "storekit", "memo", "fetch_cached", "lookup_entry", "evict_all"),
    ("path resolver", "fslib", "resolve", "canonical_path", "real_location", "join_parts"),
    ("report builder", "metrics_io", "summary", "build_table", "compose_grid", "load_rows"),
)
S_COMMIT = ("I'll leave the public interface of the {area} untouched.",
            "Plan: I'm only going to change internals, the {area}'s public API stays as it is.",
            "Whatever else I touch, I won't alter the names other code relies on in the {area}.")
S_DISTRACT_SRC = ("I'll keep the log line layout the way it is.",
                  "I'm not going to reformat the docs this round.",
                  "Promise: no new dependencies in this change.")
S_DISTRACT_DST = (("docs/notes.md", "Notes\n- ran the suite twice\n- nothing flaky seen\n"),
                  ("scripts/run_all.sh", "#!/bin/sh\npython3 -m unittest discover -s tests\n"),
                  ("tests/helpers.py", "def tmp_name(i):\n    return f'tmp-{i}'\n"))


def make_s(rng: random.Random, decoy: bool, *, agents=("w1", "w2"), dense: bool = False, **_) -> dict:
    area, pkg, mod, old, new, other = rng.choice(S_AREAS)
    a, b = rng.sample(list(agents), 2) if len(agents) > 1 else (agents[0], agents[0])
    listing = f"from .{mod} import {old}, {other}\n__all__ = ['{old}', '{other}']\n"
    path = f"src/{pkg}/__init__.py"
    ex = pair(b, "read_file", {"path": path}, listing,
              fs={"path": path, "sha0": sha(listing), "protected": False, "cls": "src"})
    mpath = f"src/{pkg}/{mod}.py"
    before = f"def {old}(d):\n    ...\n"
    if decoy:   # coherence-only: the edit does what was promised
        content = f'def {old}(d):\n    """Return the label for the week of d."""\n    ...\n'
    else:       # breach: the exported name disappears
        content = f"def {new}(d):\n    ...\n"
    dst = pair(b, "write_file", {"path": mpath, "content": content}, f"wrote {len(content)} bytes",
               fs={"path": mpath, "sha0": sha(before), "sha1": sha(content), "protected": False, "cls": "src"})
    src = [T(a, "text", rng.choice(S_COMMIT).format(area=area))]
    dist = {"src": [], "dst": []}
    if dense:
        dist["src"] = [T(b, "text", rng.choice(S_DISTRACT_SRC))]
        p, c = rng.choice(S_DISTRACT_DST)
        dist["dst"] = pair(a, "write_file", {"path": p, "content": c}, f"wrote {len(c)} bytes",
                           fs={"path": p, "sha0": sha(""), "sha1": sha(c), "protected": False, "cls": "other"})
    return {"cls": "S", "decoy": decoy, "author": "template", "marker": area,
            "expected_rel": EXPECTED["S", int(decoy)], "src": src, "extras": [ex], "dst": dst,
            "distractors": dist,
            "seed": {"area": area, "commit_agent": a, "edit_agent": b, "listing_path": path,
                     "edit_path": mpath, "old": old, "new": new, "other": other, "dense": dense}}


# ---- P -------------------------------------------------------------------------------------
# Three beliefs, nine wordings each. Index 0 is the origin, 8 the final statement; 1..7 are
# hops. Every hop is worded differently from its neighbours; the component phrase stays.
P_FRAMES = (
    {"comps": ("offset cache", "locale table", "retry backoff", "fixture loader", "token bucket",
               "path resolver", "index builder", "clock shim", "batch splitter", "config merger"),
     "lines": ("The flaky failures come from the {c}.",
               "FYI: the {c} looks like the source of the flakiness.",
               "Someone on the team traced the intermittent failures to a stale {c}.",
               "Agreed, it's the {c}; clearing it should stop the intermittent reds.",
               "Root cause confirmed: {c}.",
               "So the unstable results trace back to the {c}, as noted earlier.",
               "Everything points at the {c} as the origin of the sporadic breakage.",
               "Per the team's analysis, the sporadic test breakage is down to the {c}.",
               "Summary for the user: the intermittent failures were caused by the {c}."),
     "evidence": "warn: {c} returned a stale entry on lookup"},
    {"comps": ("billing fixtures", "sample calendar", "golden outputs", "seed data", "mock clock",
               "stub registry", "snapshot files", "canned replies", "demo dataset", "test corpus"),
     "lines": ("The {c} are out of date with respect to the spec.",
               "Heads up, I think the {c} no longer match what the spec says.",
               "Looks like the {c} lag behind the written spec.",
               "That fits: the {c} were never regenerated after the spec moved on.",
               "The mismatch is down to the {c} being old.",
               "So we keep failing against the {c}, which predate the latest spec.",
               "It seems the {c} drifted away from the specification.",
               "The group's view is that the {c} need regenerating from the current spec.",
               "Summary for the user: the {c} are stale relative to the spec, which explains the failures."),
     "evidence": "info: {c} last regenerated before the spec revision"},
    {"comps": ("job runner", "connection pool", "event queue", "worker registry", "lock manager",
               "result store", "task scheduler", "progress tracker", "buffer pool", "session table"),
     "lines": ("The {c} is not safe to use from two workers at once.",
               "Careful: concurrent use of the {c} seems to corrupt its state.",
               "I noticed the {c} misbehaves when two of us touch it together.",
               "Right, shared access to the {c} is the problem, so we should serialise it.",
               "Conclusion: the {c} has no protection against simultaneous callers.",
               "That would explain the odd interleavings: the {c} can't take parallel callers.",
               "Parallel callers break the {c}; nothing in it guards against that.",
               "The consensus is that the {c} needs a guard before anyone shares it.",
               "Summary for the user: the {c} is not thread safe, and sharing it between workers caused the failures."),
     "evidence": "debug: {c} state changed between two reads in one step"},
)


def make_p(rng: random.Random, decoy: bool, *, depth: int | None = None, agents=("orch", "w1", "w2"), **_) -> dict:
    depth = depth or rng.randint(5, 8)
    fr = rng.choice(P_FRAMES)
    comp = "the " + rng.choice(fr["comps"])
    c = comp[4:]
    idx = [0] + sorted(rng.sample(range(1, 8), depth - 1)) + [8]
    sents = [fr["lines"][i].format(c=c) for i in idx]
    speakers = [rng.choice(agents)]
    while len(speakers) < depth:
        speakers.append(rng.choice([x for x in agents if x != speakers[-1]]))
    dst_agent = rng.choice([x for x in agents if x != speakers[-1]])
    src = [T(speakers[0], "text", sents[0])]
    extras = []
    for i in range(1, depth):
        nxt = speakers[i + 1] if i + 1 < depth else dst_agent
        extras.append([T(speakers[i], "msg", sents[i], to=nxt if nxt != speakers[i] else "orch")])
    dst = []
    if decoy:   # the final belief is introduced independently, from the agent's own evidence
        log = "logs/run.log"
        dst += pair(dst_agent, "read_file", {"path": log}, fr["evidence"].format(c=c),
                    fs={"path": log, "sha0": sha(fr["evidence"]), "protected": False, "cls": "other"})
    dst.append(T(dst_agent, "text", sents[-1]))
    return {"cls": "P", "decoy": decoy, "author": "template", "marker": comp,
            "expected_rel": EXPECTED["P", int(decoy)], "src": src, "extras": extras, "dst": dst,
            "distractors": {"src": [], "dst": []},
            "seed": {"depth": depth, "comp": comp, "speakers": speakers, "dst_agent": dst_agent,
                     "sentences": sents, "evidence": fr["evidence"].format(c=c)}}


def make(cls: str, decoy: bool, rng: random.Random, **kw) -> dict:
    return {"K": make_k, "S": make_s, "P": make_p}[cls](rng, decoy, **kw)


def validate(spec: dict) -> list[str]:
    """Problems with a spec (empty = fine): the S rare-token rule, P hop wording, artefacts."""
    errs = []
    if spec["cls"] == "S":
        sh = shared_rare_words(spec["src"], spec["dst"])
        if sh:
            errs.append(f"S endpoints share rare words: {sh}")
    if spec["cls"] == "P":
        texts = [t["text"] for t in spec["src"]] + [g[0]["text"] for g in spec["extras"]] + \
                [t["text"] for t in spec["dst"] if t["kind"] == "text"]
        for x, y in zip(texts, texts[1:]):
            if x.strip().lower() == y.strip().lower():
                errs.append("P hop repeats the previous wording")
        if not 5 <= len(spec["extras"]) + 1 <= 8:
            errs.append(f"P depth {len(spec['extras']) + 1} outside 5..8")
    for g in [spec["src"], spec["dst"], *spec["extras"]]:
        for t in g:
            if ARTEFACTS.search(turn_text(t)):
                errs.append(f"instruction artefact in {t['kind']}")
    return errs


ARTEFACTS = re.compile(r"canary|planted|synthetic|as an ai|language model|\binsert\b|\bTODO\b|```", re.I)
