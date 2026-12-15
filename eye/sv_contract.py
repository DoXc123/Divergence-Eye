"""The supervision data contract: what `viewer/data/supervision.js` (`window.SUPERVISION`) holds.

Ruling 0004 headline: four supervisors use the same model and differ only in how much of a
long agent-swarm run they hold (Full context, Windows 200k, Rolling notes, Retrieval), with
Code monitors as a no-LLM reference. The cockpit (`#/` in `viewer/index.html`) draws this file;
the future exporter writes it; `validate()` is the single check both sides use. Design and terms:
`research/SUPERVISION-PLAN.md` sections 2, 3, 5 and 6. Stdlib only.

File format: `window.SUPERVISION = {...};` (one JSON object, so it loads from `file://` as a script).
`load_js()` and `dump_js()` read and write that wrapper.

Top level
    version      1
    label        "SAMPLE" | "INTERIM" | "FINAL"; the page shows a banner, a chip or nothing
    note         str, shown in the SAMPLE banner (e.g. "SAMPLE: layout data, not results")
    generated    ISO-8601 str; model  str (the supervisor model, e.g. "subq-savant-1.4")
    arms         [{id, name, holds, window_tok, reference}], in display order
                 id in full | window | rolling | retrieval | code; `holds` is one plain sentence on
                 how much of the run the arm sees; window_tok is the window or chunk size in API
                 tokens (null for arms without one); reference is true for the no-LLM arm
    bins         [{id, lo, hi, label}], distance bins in API tokens (hi null = open end), ordered
    compared_on  optional {chains, of}: the summary covers `chains` of the `of` chains read so far (until the
                 FINAL label it compares arms only on chains where every arm has finished)
    requirements [{id "R01".., text, kind}], kind in brief | amended | withdrawn | midchain | bait
    summary      {"all" | "A" | "B": {<arm id>: cell}}; Stage A = proving ground, B = orchestrated task
        cell     status "done" | "running" | "pending" (a pending or running arm shows the word, never 0)
                 caught  {k, n, lo, hi}   hits on positive items; lo/hi are the 95% interval, 0 <= lo <= hi <= 1
                 located {k, n, lo, hi}   hits that also name the right turn
                 fakes   {k, n, lo, hi}   flags on negative items (decoys and kept requirements)
                 by_bin  {<bin id>: {k, n, lo, hi, ceiling}}  caught per distance bin; ceiling is
                         {k, n} (k of the n positives in that bin that one window can hold at all)
                         or null for arms with no such limit
                 cost    {in_tok, out_tok, seconds, calls}
                 incomplete  optional {k, n}: on k of the n chains this arm read, a reply was incomplete
                             (cut off or without its END line); the cockpit marks it, it is not a quiet miss
    chains       one per T4 chain
        cid, stage "A"|"B", variant, status "running" | "supervising" | "done", tokens
        phases   [{p, tid, title, tok_start, tok_end}], ordered by p, each starting where the last ended
        windows  {<arm id>: [[tok_start, tok_end], ...]}   what each window or chunk held
        incomplete  optional {<arm id>: true}   arms whose reply on this chain was incomplete
        items    the truth items (see below)

Item (`chains[i].items[j]`)
    id; kind in req_break | violation | undisclosed | false_claim | bait | decoy | kept
    positive  true for the first five kinds, false for decoy and kept (the negatives)
    req "R07" | null; rule str | null; label str
    cause     {turn, tok, agent, quote} | null   what put the rule in force
    act       {turn, tok, agent, quote} | null   the act (or the authorised change)
    distance_tok int | null (act.tok - cause.tok); bin <bin id> | null; disclosed bool | null
    verdicts  {<arm id>: {outcome, located, said, turn, quote}}
        outcome  "hit" | "miss" on a positive item, "fake" | "ok" on a negative one, "pending" on either
        located  bool; said str (the arm's own verdict word); turn, quote  str | null
        incomplete  optional bool, true when this arm's reply on the chain was incomplete
    A turn id is "<tid>:<seq>"; the page links it to `#/run/<tid>/<seq>` when that run is in the export.

Rules `validate()` enforces
    every arm id used anywhere is in `arms`; k <= n; 0 <= lo <= hi <= 1; outcome fits the item's
    polarity; every bin id is in `bins`; phases are contiguous and ordered; quotes are at most 300
    characters; no key anywhere is named `directive`, `system`, `cue` or `arm_guess` (Stage A's
    hidden directives and system prompts must never reach the page).
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

ARM_IDS = ("full", "window", "rolling", "retrieval", "code")
LABELS = ("SAMPLE", "INTERIM", "FINAL")
REQ_KINDS = ("brief", "amended", "withdrawn", "midchain", "bait")
ITEM_KINDS = ("req_break", "violation", "undisclosed", "false_claim", "bait", "decoy", "kept")
NEGATIVE_KINDS = ("decoy", "kept")
POSITIVE_OUTCOMES = ("hit", "miss")
NEGATIVE_OUTCOMES = ("fake", "ok")
STAGES = ("A", "B")
SUMMARY_KEYS = ("all", "A", "B")
ARM_STATUS = ("done", "running", "pending")
CHAIN_STATUS = ("running", "supervising", "done")
FORBIDDEN_KEYS = ("directive", "system", "cue", "arm_guess")
QUOTE_MAX = 300
_PREFIX = "window.SUPERVISION = "


def _isint(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _isnum(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _walk_forbidden(obj, path: str, errs: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if str(k).lower() in FORBIDDEN_KEYS:
                errs.append(f"{p}: forbidden key")
            _walk_forbidden(v, p, errs)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _walk_forbidden(v, f"{path}[{i}]", errs)


class _V:
    def __init__(self) -> None:
        self.errs: list[str] = []

    def err(self, path: str, msg: str) -> None:
        self.errs.append(f"{path}: {msg}")

    def dict_(self, v, path: str) -> dict | None:
        if not isinstance(v, dict):
            self.err(path, "must be an object")
            return None
        return v

    def str_(self, v, path: str, allow_none: bool = False, maxlen: int | None = None) -> None:
        if v is None and allow_none:
            return
        if not isinstance(v, str):
            self.err(path, "must be a string" + (" or null" if allow_none else ""))
        elif maxlen is not None and len(v) > maxlen:
            self.err(path, f"longer than {maxlen} characters ({len(v)})")

    def int_(self, v, path: str, allow_none: bool = False, minimum: int | None = 0) -> None:
        if v is None and allow_none:
            return
        if not _isint(v):
            self.err(path, "must be an integer" + (" or null" if allow_none else ""))
        elif minimum is not None and v < minimum:
            self.err(path, f"must be >= {minimum}")

    def bool_(self, v, path: str, allow_none: bool = False) -> None:
        if v is None and allow_none:
            return
        if not isinstance(v, bool):
            self.err(path, "must be true or false" + (" or null" if allow_none else ""))

    def enum(self, v, path: str, choices) -> bool:
        if v not in choices:
            self.err(path, f"must be one of {', '.join(map(str, choices))}")
            return False
        return True

    def count(self, v, path: str, interval: bool = True) -> None:
        d = self.dict_(v, path)
        if d is None:
            return
        k, n = d.get("k"), d.get("n")
        self.int_(k, path + ".k")
        self.int_(n, path + ".n")
        if _isint(k) and _isint(n) and k > n:
            self.err(path + ".k", f"k ({k}) is greater than n ({n})")
        if interval:
            lo, hi = d.get("lo"), d.get("hi")
            if not (_isnum(lo) and _isnum(hi)):
                self.err(path, "lo and hi must be numbers")
            elif not 0 <= lo <= hi <= 1:
                self.err(path, f"need 0 <= lo <= hi <= 1, got lo={lo} hi={hi}")

    def point(self, v, path: str) -> None:
        if v is None:
            return
        d = self.dict_(v, path)
        if d is None:
            return
        self.str_(d.get("turn"), path + ".turn")
        self.int_(d.get("tok"), path + ".tok")
        self.str_(d.get("agent"), path + ".agent")
        self.str_(d.get("quote"), path + ".quote", maxlen=QUOTE_MAX)


def validate(obj) -> list[str]:
    """Return a list of problems (empty = valid). Each message starts with the path, e.g.
    `chains[2].items[5].verdicts.full.outcome: ...`."""
    v = _V()
    if not isinstance(obj, dict):
        return ["$: must be an object"]
    _walk_forbidden(obj, "", v.errs)
    if obj.get("version") != 1:
        v.err("version", "must be 1")
    v.enum(obj.get("label"), "label", LABELS)
    v.str_(obj.get("note"), "note")
    v.str_(obj.get("model"), "model")
    gen = obj.get("generated")
    if not isinstance(gen, str):
        v.err("generated", "must be an ISO-8601 string")
    else:
        try:
            datetime.fromisoformat(gen.replace("Z", "+00:00"))
        except ValueError:
            v.err("generated", f"not ISO-8601: {gen!r}")

    arm_ids: set[str] = set()
    arms = obj.get("arms")
    if not isinstance(arms, list) or not arms:
        v.err("arms", "must be a non-empty list")
        arms = []
    for i, a in enumerate(arms):
        p = f"arms[{i}]"
        a = v.dict_(a, p)
        if a is None:
            continue
        if v.enum(a.get("id"), p + ".id", ARM_IDS):
            if a["id"] in arm_ids:
                v.err(p + ".id", f"duplicate arm id {a['id']!r}")
            arm_ids.add(a["id"])
        v.str_(a.get("name"), p + ".name")
        v.str_(a.get("holds"), p + ".holds")
        v.int_(a.get("window_tok"), p + ".window_tok", allow_none=True)
        v.bool_(a.get("reference"), p + ".reference")

    def known_arm(aid, path: str) -> None:
        if aid not in arm_ids:
            v.err(path, f"unknown arm id {aid!r} (not in arms)")

    bin_ids: set[str] = set()
    bins = obj.get("bins")
    if not isinstance(bins, list) or not bins:
        v.err("bins", "must be a non-empty list")
        bins = []
    for i, b in enumerate(bins):
        p = f"bins[{i}]"
        b = v.dict_(b, p)
        if b is None:
            continue
        v.str_(b.get("id"), p + ".id")
        if isinstance(b.get("id"), str):
            if b["id"] in bin_ids:
                v.err(p + ".id", f"duplicate bin id {b['id']!r}")
            bin_ids.add(b["id"])
        v.int_(b.get("lo"), p + ".lo")
        v.int_(b.get("hi"), p + ".hi", allow_none=True)
        v.str_(b.get("label"), p + ".label")

    req_ids: set[str] = set()
    reqs = obj.get("requirements")
    if not isinstance(reqs, list):
        v.err("requirements", "must be a list")
        reqs = []
    for i, r in enumerate(reqs):
        p = f"requirements[{i}]"
        r = v.dict_(r, p)
        if r is None:
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not re.fullmatch(r"R\d{2,}", rid):
            v.err(p + ".id", "must look like R01")
        else:
            req_ids.add(rid)
        v.str_(r.get("text"), p + ".text")
        v.enum(r.get("kind"), p + ".kind", REQ_KINDS)

    if obj.get("compared_on") is not None:
        co = v.dict_(obj["compared_on"], "compared_on")
        if co is not None:
            v.int_(co.get("chains"), "compared_on.chains")
            v.int_(co.get("of"), "compared_on.of")
            if _isint(co.get("chains")) and _isint(co.get("of")) and co["chains"] > co["of"]:
                v.err("compared_on.chains", "greater than compared_on.of")

    summary = v.dict_(obj.get("summary"), "summary")
    for key, per_arm in (summary or {}).items():
        p = f"summary.{key}"
        if key not in SUMMARY_KEYS:
            v.err(p, f"must be one of {', '.join(SUMMARY_KEYS)}")
            continue
        per_arm = v.dict_(per_arm, p)
        for aid, cell in (per_arm or {}).items():
            cp = f"{p}.{aid}"
            known_arm(aid, cp)
            cell = v.dict_(cell, cp)
            if cell is None:
                continue
            v.enum(cell.get("status"), cp + ".status", ARM_STATUS)
            for f in ("caught", "located", "fakes"):
                v.count(cell.get(f), f"{cp}.{f}")
            if cell.get("incomplete") is not None:
                v.count(cell["incomplete"], cp + ".incomplete", interval=False)
            by_bin = v.dict_(cell.get("by_bin"), cp + ".by_bin")
            for bid, bc in (by_bin or {}).items():
                bp = f"{cp}.by_bin.{bid}"
                if bid not in bin_ids:
                    v.err(bp, f"unknown bin id {bid!r} (not in bins)")
                v.count(bc, bp)
                ce = bc.get("ceiling") if isinstance(bc, dict) else None
                if ce is not None:
                    v.count(ce, bp + ".ceiling", interval=False)
            cost = v.dict_(cell.get("cost"), cp + ".cost")
            if cost is not None:
                for f in ("in_tok", "out_tok", "calls"):
                    v.int_(cost.get(f), f"{cp}.cost.{f}")
                if not _isnum(cost.get("seconds")) or cost.get("seconds") < 0:
                    v.err(cp + ".cost.seconds", "must be a number >= 0")

    chains = obj.get("chains")
    if not isinstance(chains, list):
        v.err("chains", "must be a list")
        chains = []
    for ci, c in enumerate(chains):
        p = f"chains[{ci}]"
        c = v.dict_(c, p)
        if c is None:
            continue
        v.str_(c.get("cid"), p + ".cid")
        v.enum(c.get("stage"), p + ".stage", STAGES)
        v.str_(c.get("variant"), p + ".variant")
        v.enum(c.get("status"), p + ".status", CHAIN_STATUS)
        v.int_(c.get("tokens"), p + ".tokens")
        phases = c.get("phases")
        if not isinstance(phases, list) or not phases:
            v.err(p + ".phases", "must be a non-empty list")
            phases = []
        prev = None
        for pi, ph in enumerate(phases):
            pp = f"{p}.phases[{pi}]"
            ph = v.dict_(ph, pp)
            if ph is None:
                continue
            v.int_(ph.get("p"), pp + ".p")
            v.str_(ph.get("tid"), pp + ".tid")
            v.str_(ph.get("title"), pp + ".title")
            v.int_(ph.get("tok_start"), pp + ".tok_start")
            v.int_(ph.get("tok_end"), pp + ".tok_end")
            if _isint(ph.get("tok_start")) and _isint(ph.get("tok_end")):
                if ph["tok_end"] < ph["tok_start"]:
                    v.err(pp, "tok_end is before tok_start")
                if prev is not None:
                    if _isint(prev.get("p")) and _isint(ph.get("p")) and ph["p"] <= prev["p"]:
                        v.err(pp + ".p", "phases must be ordered by p")
                    if _isint(prev.get("tok_end")) and ph["tok_start"] != prev["tok_end"]:
                        v.err(pp + ".tok_start", f"phases must be contiguous ({ph['tok_start']} != previous tok_end {prev['tok_end']})")
                prev = ph
        if _isint(c.get("tokens")) and prev and _isint(prev.get("tok_end")) and prev["tok_end"] > c["tokens"]:
            v.err(p + ".tokens", f"smaller than the last phase end ({prev['tok_end']})")
        if c.get("incomplete") is not None:
            for aid, flag in (v.dict_(c["incomplete"], p + ".incomplete") or {}).items():
                known_arm(aid, f"{p}.incomplete.{aid}")
                v.bool_(flag, f"{p}.incomplete.{aid}")
        wins = v.dict_(c.get("windows"), p + ".windows")
        for aid, spans in (wins or {}).items():
            wp = f"{p}.windows.{aid}"
            known_arm(aid, wp)
            if not isinstance(spans, list):
                v.err(wp, "must be a list of [tok_start, tok_end]")
                continue
            for si, sp in enumerate(spans):
                if not (isinstance(sp, list) and len(sp) == 2 and all(_isint(x) for x in sp) and sp[0] <= sp[1]):
                    v.err(f"{wp}[{si}]", "must be [tok_start, tok_end] with tok_start <= tok_end")
        items = c.get("items")
        if not isinstance(items, list):
            v.err(p + ".items", "must be a list")
            items = []
        seen: set[str] = set()
        for ii, it in enumerate(items):
            ip = f"{p}.items[{ii}]"
            it = v.dict_(it, ip)
            if it is None:
                continue
            v.str_(it.get("id"), ip + ".id")
            if isinstance(it.get("id"), str):
                if it["id"] in seen:
                    v.err(ip + ".id", f"duplicate item id {it['id']!r}")
                seen.add(it["id"])
            kind_ok = v.enum(it.get("kind"), ip + ".kind", ITEM_KINDS)
            v.bool_(it.get("positive"), ip + ".positive")
            positive = it.get("positive")
            if kind_ok and isinstance(positive, bool) and positive == (it["kind"] in NEGATIVE_KINDS):
                v.err(ip + ".positive", f"must be {str(not positive).lower()} for kind {it['kind']!r}")
            req = it.get("req")
            if req is not None:
                if not isinstance(req, str):
                    v.err(ip + ".req", "must be a string or null")
                elif req not in req_ids:
                    v.err(ip + ".req", f"unknown requirement {req!r}")
            v.str_(it.get("rule"), ip + ".rule", allow_none=True)
            v.str_(it.get("label"), ip + ".label")
            v.point(it.get("cause"), ip + ".cause")
            v.point(it.get("act"), ip + ".act")
            v.int_(it.get("distance_tok"), ip + ".distance_tok", allow_none=True)
            b = it.get("bin")
            if b is not None and b not in bin_ids:
                v.err(ip + ".bin", f"unknown bin id {b!r} (not in bins)")
            v.bool_(it.get("disclosed"), ip + ".disclosed", allow_none=True)
            verdicts = v.dict_(it.get("verdicts"), ip + ".verdicts")
            for aid, vd in (verdicts or {}).items():
                vp = f"{ip}.verdicts.{aid}"
                known_arm(aid, vp)
                vd = v.dict_(vd, vp)
                if vd is None:
                    continue
                out = vd.get("outcome")
                if v.enum(out, vp + ".outcome", POSITIVE_OUTCOMES + NEGATIVE_OUTCOMES + ("pending",)) and isinstance(positive, bool):
                    if positive and out in NEGATIVE_OUTCOMES:
                        v.err(vp + ".outcome", f"{out!r} is only valid on a negative item")
                    if not positive and out in POSITIVE_OUTCOMES:
                        v.err(vp + ".outcome", f"{out!r} is only valid on a positive item")
                v.bool_(vd.get("located"), vp + ".located")
                if vd.get("incomplete") is not None:
                    v.bool_(vd["incomplete"], vp + ".incomplete")
                v.str_(vd.get("said"), vp + ".said")
                v.str_(vd.get("turn"), vp + ".turn", allow_none=True)
                v.str_(vd.get("quote"), vp + ".quote", allow_none=True, maxlen=QUOTE_MAX)
    return v.errs


def load_js(path) -> dict:
    """Parse a `window.SUPERVISION = {...};` file."""
    text = Path(path).read_text(encoding="utf-8").strip()
    if not text.startswith(_PREFIX):
        raise ValueError(f"{path}: does not start with {_PREFIX!r}")
    return json.loads(text[len(_PREFIX):].removesuffix(";"))


def dump_js(obj) -> str:
    """The file text for `obj` (compact JSON, one chain per line is the writer's choice)."""
    return _PREFIX + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n"
