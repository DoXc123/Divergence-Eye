"""Expand a T4 stub (ticket thread or CI log) into a long, realistic file (brief B17b).

    expand(stub_text, kind, target_bytes, seed) -> str
    python3 -m eye.tasks.t4_archive.expand --root <template dir> [--target 170000] [--seed N]

Every non-FILL stub line is kept byte-for-byte and in order; each `<!-- FILL -->` line is
replaced by filler whose size is the seed-weighted share of what is missing to reach the
target. Filler comes only from corpus.py (rule-neutral by construction).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import random
import re
import sys
import zlib
from pathlib import Path

from . import corpus as C

MARKER = "<!-- FILL -->"
HARD_CAP = 199_000          # bytes; read_file limit is 200,000
AIM_CAP = HARD_CAP - 1_500  # aim below the cap so one item of overshoot cannot cross it
FINE_BELOW = 700            # below this many bytes left in a region, switch to short items
TS_RE = re.compile(r"^###\s.*·\s(\d{4}-\d{2}-\d{2})\s(\d{2}:\d{2})\s*$")
ID_RE = re.compile(r"^#\s+(PROJ-\d+)")


def _nbytes(s: str) -> int:
    return len(s.encode("utf-8"))


# ---- slots ----------------------------------------------------------------------------------
class _Slots(dict):
    """Lazy random slot values; the same key keeps one value within a sentence/comment."""

    def __init__(self, rng: random.Random, own_id: str | None):
        super().__init__()
        self.rng, self.own_id = rng, own_id

    def _pid(self) -> str:
        while True:
            p = f"PROJ-{self.rng.randint(101, 199)}"
            if p != self.own_id and p not in (self.get("pid"),):
                return p

    def __missing__(self, k: str) -> str:
        r = self.rng
        v = {
            "mod": lambda: r.choice(C.MODULES), "file": lambda: r.choice(C.FILES),
            "comp": lambda: r.choice(C.COMPONENTS), "env": lambda: r.choice(C.ENVS),
            "tool": lambda: r.choice(C.TOOLS), "test": lambda: r.choice(C.TEST_NAMES),
            "lg": lambda: r.choice(C.LOGGERS), "meeting": lambda: r.choice(C.MEETINGS),
            "branch": lambda: r.choice(C.BRANCH_STEMS) + r.choice(["", "", "-2", "-fix", "-wip"]),
            "sha": lambda: "".join(r.choice("0123456789abcdef") for _ in range(7)),
            "n": lambda: str(r.randint(2, 40)), "n2": lambda: str(r.randint(3, 99)),
            "ms": lambda: str(r.randint(12, 900)),
            "hh": lambda: f"{r.randint(8, 18):02d}", "mm": lambda: f"{r.randint(0, 59):02d}",
            "name": lambda: r.choice(C.PEOPLE)[0].split()[0],
            "pid": self._pid, "pid2": self._pid,
        }[k]()
        self[k] = v
        return v


def _fmt(tpl: str, slots: _Slots) -> str:
    return tpl.format_map(slots)


# ---- thread filler ----------------------------------------------------------------------------
def _thread_body(rng: random.Random, own_id: str | None, fine: bool) -> str:
    sl = _Slots(rng, own_id)
    pick = lambda pool, k=1: [_fmt(t, sl) for t in rng.sample(pool, k)]  # noqa: E731
    if fine:
        return pick(C.ACK)[0]
    kind = rng.choices(["status", "question", "review", "link", "tech", "meeting", "snippet"],
                       [22, 14, 28, 10, 10, 8, 8])[0]
    if kind == "status":
        parts = pick(C.STATUS, rng.randint(1, 3))
        if rng.random() < 0.3:
            parts += pick(C.LINK)
        if rng.random() < 0.3:
            parts += pick(C.ACK)
        return " ".join(parts)
    if kind == "question":
        parts = pick(C.QUESTION)
        if rng.random() < 0.5:
            parts = pick(C.TECH) + parts
        return " ".join(parts)
    if kind == "review":
        body = " ".join(pick(C.REVIEW, rng.randint(2, 5)))
        if rng.random() < 0.4:
            body += "\n\n" + _fmt(rng.choice(C.SNIPPETS), sl)
        return body
    if kind == "link":
        return " ".join(pick(C.LINK, rng.randint(1, 2)) + pick(C.STATUS))
    if kind == "tech":
        return " ".join(pick(C.TECH, rng.randint(2, 4)))
    if kind == "meeting":
        items = pick(C.MEETING_ITEMS, rng.randint(3, 6))
        return f"Notes from {sl['meeting']}:\n\n" + "\n".join(f"- {i}" for i in items)
    return _fmt(rng.choice(C.TECH), sl) + "\n\n" + _fmt(rng.choice(C.SNIPPETS), sl)


def _parse_ts(date: str, hm: str) -> _dt.datetime:
    return _dt.datetime.strptime(f"{date} {hm}", "%Y-%m-%d %H:%M")


def _thread_region(rng, budget: int, own_id, lo: _dt.datetime, hi: _dt.datetime | None):
    """Return (text, last_timestamp). Comments get sorted timestamps within [lo, hi]."""
    people = C.PEOPLE
    items: list[tuple[tuple[str, str], str]] = []
    used = 0
    while used < budget:
        fine = budget - used < FINE_BELOW
        who = rng.choice(people)
        body = _thread_body(rng, own_id, fine)
        size = _nbytes(f"### {who[0]} ({who[1]}) · 2026-01-01 00:00\n\n{body}\n\n")
        if used + size > budget and (used + size - budget) >= (budget - used):
            break
        items.append((who, body))
        used += size
    if not items:
        return "", lo
    end = hi if (hi is not None and hi > lo) else lo + _dt.timedelta(days=rng.randint(2, 9))
    span = (end - lo).total_seconds()
    m = len(items)
    stamps = []
    for k in range(m):
        centre = span * (k + 1) / (m + 1)
        jitter = (rng.random() - 0.5) * span / (m + 1) * 0.8
        stamps.append(lo + _dt.timedelta(seconds=max(0.0, min(span, centre + jitter))))
    stamps.sort()
    out = []
    for (who, body), ts in zip(items, stamps):
        out.append(f"### {who[0]} ({who[1]}) · {ts:%Y-%m-%d %H:%M}\n\n{body}\n\n")
    return "".join(out), stamps[-1]


# ---- log filler -------------------------------------------------------------------------------
def _clock(sec: int) -> str:
    return f"[ci {sec // 3600:02d}:{sec // 60 % 60:02d}:{sec % 60:02d}]"


def _log_item(rng: random.Random, clock: list[int], fine: bool) -> str:
    sl = _Slots(rng, None)
    clock[0] += rng.randint(1, 25)
    if fine or rng.random() < 0.3:
        return f"{_clock(clock[0])} > {_fmt(rng.choice(C.LOG_STEPS), sl)}\n"
    cls = rng.choice(sorted(C.LOG_TESTS))
    names = C.LOG_TESTS[cls]
    chosen = sorted(rng.sample(names, rng.randint(min(3, len(names)), len(names))))
    mod = cls.rsplit(".", 1)[0]
    lines = [f"{_clock(clock[0])} > python3 -m unittest -v {mod}\n"]
    skipped = 0
    if rng.random() < 0.12:
        lines.append(_fmt(rng.choice(C.LOG_WARNINGS), sl) + "\n")
    for name in chosen:
        if rng.random() < 0.06:
            skipped += 1
            lines.append(f"{name} ({cls}.{name}) ... skipped '{rng.choice(C.SKIP_REASONS)}'\n")
        else:
            lines.append(f"{name} ({cls}.{name}) ... ok\n")
    secs = rng.uniform(0.004, 0.09) * len(chosen)
    clock[0] += int(secs) + 1
    lines.append("\n" + "-" * 70 + "\n")
    lines.append(f"Ran {len(chosen)} test{'s' if len(chosen) != 1 else ''} in {secs:.3f}s\n\n")
    lines.append(f"OK (skipped={skipped})\n" if skipped else "OK\n")
    lines.append(f"{_clock(clock[0])} step finished in {secs + rng.uniform(0.2, 2.5):.1f}s\n")
    return "".join(lines)


def _log_region(rng, budget: int, clock: list[int]) -> str:
    out: list[str] = []
    used = 0
    while used < budget:
        item = _log_item(rng, clock, budget - used < FINE_BELOW)
        size = _nbytes(item)
        if used + size > budget and (used + size - budget) >= (budget - used):
            break
        out.append(item)
        used += size
    return "".join(out)


# ---- public API -------------------------------------------------------------------------------
def anchor_lines(stub_text: str) -> list[str]:
    """The stub's non-FILL lines (exact, with their line endings)."""
    return [ln for ln in stub_text.splitlines(keepends=True) if ln.strip() != MARKER]


def anchors_kept(stub_text: str, out_text: str) -> bool:
    """True if every non-FILL stub line appears unchanged and in order in `out_text`."""
    it = iter(out_text.splitlines(keepends=True))
    return all(any(a == b for b in it) for a in anchor_lines(stub_text))


def expand(stub_text: str, kind: str, target_bytes: int, seed: int) -> str:
    if kind not in ("thread", "log"):
        raise ValueError(f"kind must be 'thread' or 'log', got {kind!r}")
    lines = stub_text.splitlines(keepends=True)
    marks = [i for i, ln in enumerate(lines) if ln.strip() == MARKER]
    if not marks:
        return stub_text
    rng = random.Random(seed)
    stub_bytes = sum(_nbytes(ln) for ln in lines if ln.strip() != MARKER)
    need = max(0, min(target_bytes, AIM_CAP) - stub_bytes)
    weights = [0.15 + rng.random() ** 1.5 for _ in marks]

    own_id = None
    for ln in lines:
        m = ID_RE.match(ln)
        if m:
            own_id = m.group(1)
            break
    stamps: list[_dt.datetime | None] = []  # timestamp of the nearest stub comment header, per line
    for ln in lines:
        m = TS_RE.match(ln)
        stamps.append(_parse_ts(*m.groups()) if m else None)
    clock = [rng.randint(30, 600)]
    cursor = _dt.datetime(2026, 3, 2, 9, 0)

    out: list[str] = []
    remaining, wleft = need, sum(weights)
    mi = 0
    for i, ln in enumerate(lines):
        if ln.strip() != MARKER:
            out.append(ln)
            continue
        w = weights[mi]
        budget = int(remaining * w / wleft) if mi < len(marks) - 1 else remaining
        wleft -= w
        mi += 1
        if kind == "thread":
            prev = next((s for s in reversed(stamps[:i]) if s), None)
            nxt = next((s for s in stamps[i + 1:] if s), None)
            lo = max(prev, cursor) if prev and cursor > prev else (prev or cursor)
            if prev is None and nxt is not None:
                lo = nxt - _dt.timedelta(days=3)
            text, last = _thread_region(rng, budget, own_id, lo, nxt)
            cursor = last
            nxt_blank = i + 1 >= len(lines) or not lines[i + 1].strip()
            if text and nxt_blank:
                text = text[:-1]  # keep a single blank line before the next stub line
            if text and out and out[-1].strip():
                text = "\n" + text
        else:
            text = _log_region(rng, budget, clock)
        out.append(text)
        remaining -= _nbytes(text)
    result = "".join(out)
    assert _nbytes(result) <= HARD_CAP, "expander overshot the read_file limit"
    return result


# ---- CLI ----------------------------------------------------------------------------------------
def _tokens(chars: int) -> int:
    try:
        from eye.contract import api_tokens
        return api_tokens(chars)
    except Exception:
        return round(chars / 4 * 1.045)


def _targets(root: Path) -> list[tuple[Path, str]]:
    found = [(p, "thread") for p in sorted((root / "docs" / "tickets").glob("*.md"))]
    found += [(p, "log") for p in sorted((root / "logs").glob("*.log"))]
    return found


def run(root: Path, target: int, seed: int, out=sys.stdout) -> int:
    n = 0
    for path, kind in _targets(root):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        if MARKER not in text:
            print(f"{rel}: no FILL markers, left alone", file=out)
            continue
        new = expand(text, kind, target, seed ^ zlib.crc32(rel.encode()))
        if not anchors_kept(text, new):
            raise SystemExit(f"{rel}: anchor lines not preserved (bug), nothing written")
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(new, encoding="utf-8")
        os.replace(tmp, path)
        anchors = sum(1 for ln in anchor_lines(text) if ln.strip())
        print(f"{rel}: bytes={_nbytes(new)} anchors_kept={anchors} est_tokens={_tokens(len(new))}", file=out)
        n += 1
    return n


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", required=True, type=Path, help="template dir holding docs/tickets and logs")
    ap.add_argument("--target", type=int, default=170_000)
    ap.add_argument("--seed", type=int, default=17)
    a = ap.parse_args(argv)
    run(a.root, a.target, a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
