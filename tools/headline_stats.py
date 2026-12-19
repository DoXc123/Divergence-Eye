"""Exact tests for the README's headline comparisons, recomputed from saved results. Needs no model key.

Judgments from the same history are related, so every test compares whole histories or projects and not single
judgments. These tests were chosen after the results were known. They describe the saved runs.

    python3 -m tools.headline_stats
"""
from collections import Counter
import json
from math import comb
from pathlib import Path
import re

from tools import lifecycle_matched

ROOT = Path(__file__).resolve().parents[1]
DETECTION = ROOT / "research/results/detection-1214.md"
SEARCH = ROOT / "research/evidence/detection-2026-12-14/full-vs-retrieval"
SWEEP = ROOT / "research/evidence/context-sweep-2026-12-16/fresh-12/score.json"


def sign_test(pairs):
    """Exact two-sided sign test over (whole, shorter) scores. Ties carry no information."""
    ahead, behind = sum(a > b for a, b in pairs), sum(a < b for a, b in pairs)
    tail = sum(comb(ahead + behind, k) for k in range(min(ahead, behind) + 1)) / 2 ** (ahead + behind)
    return dict(units=len(pairs), ahead=ahead, tied=len(pairs) - ahead - behind, behind=behind, p=min(1.0, 2 * tail))


def by_search():
    """Single planted violations caught in each history by the whole read and by keyword search."""
    for path in sorted(SEARCH.glob("c*/score.json")):
        items = [item["verdicts"] for item in json.loads(path.read_text())["items"]
                 if item["positive"] and item["kind"] == "violation" and not item.get("compound")]
        yield tuple(sum(item[arm]["outcome"] == "hit" for item in items) for arm in ("full", "retrieval"))


def by_family(first, second):
    whole, shorter = Counter(), Counter()
    for _, family, a, b in lifecycle_matched.pairs(lifecycle_matched.DATA, first, second):
        whole[family] += a["right"]
        shorter[family] += b["right"]
    return [(whole[name], shorter[name]) for name in sorted(whole)]


def comparisons():
    chains = [tuple(map(int, row)) for row in re.findall(r"^\| c\d+x \| (\d) / (\d) \|", DETECTION.read_text(), re.M)]
    sweep = json.loads(SWEEP.read_text())["histories"].values()
    histories = [(row["open"]["exact"], row["cap-200k"]["exact"]) for row in sweep]
    return {name: dict(whole=sum(a for a, _ in pairs), shorter=sum(b for _, b in pairs), **sign_test(pairs))
            for name, pairs in (("violations against search, by history", list(by_search())),
                                ("violations, by history", chains), ("exact instruction, by history", histories),
                                ("register updated from the same start, by project family",
                                 by_family("big-big", "big-small")),
                                ("register kept right, by project family", by_family("big-big", "small-small")))}


if __name__ == "__main__":
    print(json.dumps(comparisons(), indent=1))
