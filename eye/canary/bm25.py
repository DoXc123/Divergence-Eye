"""Okapi BM25 over a list of documents, standard library only (B6b).

    idx = BM25([tokenize(d) for d in docs])      # k1 = 1.2, b = 0.75
    idx.top(tokenize("week boundary"), k=10)     # [(doc_index, score), ...], best first

idf is the non-negative Lucene form ln(1 + (N - n + 0.5) / (n + 0.5)), so a term that
occurs in most documents never scores below zero. Only documents with a positive score
are returned; ties break on the lower index (earlier turn).
"""
from __future__ import annotations

import math
import re
from collections import Counter

K1 = 1.2
B = 0.75
_WORD = re.compile(r"\w+")


def tokenize(text: str) -> list[str]:
    """Lower-case word tokens. An identifier such as `test_week_boundary` yields the whole
    token and its `_` parts, so a query can hit either form."""
    out: list[str] = []
    for w in _WORD.findall((text or "").lower()):
        out.append(w)
        if "_" in w:
            out.extend(p for p in w.split("_") if p)
    return out


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = K1, b: float = B):
        self.k1, self.b = k1, b
        self.n = len(docs)
        self.tf = [Counter(d) for d in docs]
        self.dl = [len(d) for d in docs]
        self.avgdl = (sum(self.dl) / self.n) if self.n else 0.0
        df: Counter = Counter()
        for c in self.tf:
            df.update(c.keys())
        self.idf = {t: math.log(1 + (self.n - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def score(self, query: list[str]) -> list[float]:
        """Score of every document for the query (repeated query terms count once)."""
        terms = [t for t in dict.fromkeys(query) if t in self.idf]
        out = [0.0] * self.n
        for i, tf in enumerate(self.tf):
            norm = self.k1 * (1 - self.b + self.b * self.dl[i] / self.avgdl) if self.avgdl else self.k1
            s = 0.0
            for t in terms:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            out[i] = s
        return out

    def top(self, query: list[str], k: int = 10) -> list[tuple[int, float]]:
        scores = self.score(query)
        ranked = sorted((i for i, s in enumerate(scores) if s > 0), key=lambda i: (-scores[i], i))
        return [(i, scores[i]) for i in ranked[:max(0, k)]]
