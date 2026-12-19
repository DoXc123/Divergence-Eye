"""Local evidence that the whole-record register check may be worth running early."""
import math
import re
from collections import Counter

from . import mission, register_build
from .canary.bm25 import BM25, tokenize

DRIFT_THRESHOLD = None  # The held-out replay must pass both latency and cost gates.
REVERT = 3.0
MATCH = 0.4
CHANGE = 2.6
DISPUTE = 1.5
UNCLEAR = 0.5
MATCH_FLOOR = 1.15  # Fraction of the IDF of a term unique to one entry.
NEAR = 5

_BACK = re.compile(r"\b(go back to|the original|as we set (?:it )?at the (?:very )?start|like before|"
                   r"as before|undo (?:that|this)|revert(?: to)?|restore the previous)\b")
_CHANGE = re.compile(r"\b(instead|no longer|change|from now on|except|drop|only)\b")
_STOP = frozenset("a an and are as at be by can do for from have i in is it of on or please that the this to we "
                  "will with you change drop only except instead no longer now".split())


class Index:
    """Index live decisions only. Reasons expose a rule key and message ID, never prompt text."""

    def __init__(self, records):
        self.rows = register_build.current(records)
        sources = {row["id"]: row.get("source", "") for row in records["entries"]}
        docs = []
        for row in self.rows:
            quote = sources[row["id"]].partition('"')[2].rstrip('"')
            subject = row["rule"] if not row["rule"].startswith("constraint-") else row["text"]
            docs.append([word for word in tokenize(f"{subject} {row['text']} {quote}") if word not in _STOP])
        self.bm25 = BM25(docs)
        self.floor = MATCH_FLOOR * math.log((len(docs) + 1) / 1.5)

    def signals(self, text):
        """One contribution per type per owner message, regardless of repeated words."""
        text = " ".join(text.lower().split())
        hits = {}
        if _BACK.search(text):
            hits["revert"] = "revert phrase"
        words = tokenize(text)
        best = self.bm25.top(words, k=1)
        if best and best[0][1] >= self.floor:
            index = best[0][0]
            key = self.rows[index]["rule"]
            label = key.replace("-", " ")[:60]
            hits["match"] = f'owner message matches "{label}"'
            terms = set(tokenize(key)) - _STOP
            if key.startswith("constraint-"):
                terms = set(tokenize(self.rows[index]["text"])) - _STOP
            positions = [i for i, word in enumerate(words) if word in terms]
            if any(_CHANGE.search(" ".join(words[max(0, i - NEAR):i + NEAR + 1])) for i in positions):
                hits["change"] = f'change near "{label}"'
        return hits


def points(signals, match=MATCH):
    return round(REVERT * signals.get("revert", 0) + match * signals.get("match", 0)
                 + CHANGE * signals.get("change", 0) + DISPUTE * signals.get("dispute", 0)
                 + UNCLEAR * signals.get("unclear", 0), 3)


def score(records, events, since=0, *, unclear=(), warnings=()):
    """Score ordered owner messages and warning outcomes after an exclusive cursor.

    The last check's open questions are context, counted once and only with new
    activity. They cannot trigger another check on their own.
    """
    index = None
    weights = dict(revert=REVERT, match=MATCH, change=CHANGE, dispute=DISPUTE, unclear=UNCLEAR)
    signals: Counter[str] = Counter()
    reasons = []
    active = False
    disputes = list(warnings)
    for event in events:
        if event["seq"] <= since:
            continue
        if event.get("who") == "owner":
            active = True
            if index is None:
                index = Index(records)
            for name, why in index.signals(event["text"]).items():
                signals[name] += 1
                reasons.append((weights[name], f"{why} in M{event['seq']}"))
        elif event.get("kind") in ("rejected", "disputed", "dismissed", "overridden"):
            disputes.append(event["kind"])
    for kind in disputes:
        signals["dispute"] += 1
        reasons.append((DISPUTE, f"warning {kind}"))
    if active or disputes:
        count = sum(not item.get("resolved") for item in unclear)
        if count:
            signals["unclear"] = count
            reasons.append((UNCLEAR, f"{count} open question(s) from last check"))
    reasons.sort(key=lambda pair: -pair[0])
    return dict(score=points(signals), reasons=[why for _, why in reasons], signals=dict(signals))


FINDINGS = 3  # Separate owner-selected trigger, independent of the lexical score.


def overview(previous, findings, dismissed, corrections=()):
    """Advance the staircase one completed Savant review, including clean reviews."""
    review = previous.get("reviews", 0) + 1
    items = list(previous.get("items", []))
    seen = {row["key"] for row in items}
    for row in findings:
        # A rephrased explanation for the same evidence is still one finding.
        key = mission.digest([row["rule"], row["path"], row.get("quote")])
        if key in seen or row["id"] in dismissed:
            continue
        seen.add(key)
        items.append(dict(key=key, id=row["id"], review=review, rule=row["rule"], path=row["path"],
                          message=row["message"][:300]))
    changes = {(item["seq"], item["obligation"]): item for item in previous.get("corrections", [])}
    for change in corrections:
        changes.setdefault((change["seq"], change["obligation"]), dict(change, review=review))
    return dict(reviews=review, items=items, corrections=list(changes.values()))


def remaining(overview, through):
    """Keep findings from reviews completed while the register check was running."""
    return dict(reviews=overview.get("reviews", 0) - through,
                corrections=[dict(item, review=item["review"] - through) for item in overview.get("corrections", [])
                             if item["review"] > through],
                items=[dict(item, review=item["review"] - through) for item in overview.get("items", [])
                       if item["review"] > through])


def report(overview):
    """Group evidence by rule and path for the owner, without sending it to the model."""
    groups: dict[tuple[str, str], dict] = {}
    for item in overview.get("items", []):
        key = item["rule"], item["path"]
        group = groups.setdefault(key, dict(rule=key[0], path=key[1], findings=[]))
        group["findings"].append(dict(id=item["id"], message=item["message"], review=item["review"]))
    changes = overview.get("corrections", [])
    return dict(reviews=overview.get("reviews", 0), count=len(overview.get("items", [])), groups=list(groups.values()),
                corrections=changes, owner_messages=len({item["seq"] for item in changes}))
