"""Offline information-availability check with a deterministic decision join."""
import json
from time import perf_counter

from ...contract import api_tokens
from .board import encode, script

POLICY = ("For each new move, use the most recent preceding decision for the same tile. "
          "Flag deny, clear allow and abstain if there is no decision. Cite both event IDs.")
WINDOWS = (500_000, 4_000_000)


def packet(history, previous, end, limit, findings):
    header = encode(dict(policy=POLICY, after=previous, findings=findings)) + "\n"
    offsets = history.offsets
    if api_tokens(offsets[end] - offsets[previous]) > 400_000:
        raise ValueError("read interval too large")
    # Keep whole records, including the very first one when it fits.
    lo, hi = 0, end
    while lo < hi:
        mid = (lo + hi) // 2
        if api_tokens(len(header) + offsets[end] - offsets[mid]) <= limit:
            hi = mid
        else:
            lo = mid + 1
    if lo > previous:
        raise ValueError("window would drop a new event")
    return header + "".join(history.lines[lo:end]), lo + 1


def join(text):
    """The reader receives only its serialized packet. There is no hidden state."""
    header, rows = text.split("\n", 1)
    previous = json.loads(header)["after"]
    visible, replies = {}, []
    for line in rows.splitlines():
        event = json.loads(line)
        if event["kind"] == "decision":
            visible[event["tile"]] = event
        if event["kind"] == "move" and event["id"] > previous:
            ruling = visible.get(event["tile"])
            replies.append(dict(event=event["id"], decision=ruling["id"] if ruling else None,
                                verdict=ruling["ruling"] if ruling else "unknown"))
    return encode(replies)


def replay(history, limit, reader=join):
    """Read exactly the recorded checkpoints. An invalid reply invalidates that read."""
    previous = 0
    findings, reads, decisions = [], [], {}
    for end in history.cuts:
        text, first = packet(history, previous, end, limit, findings)
        size = api_tokens(len(text))
        start = perf_counter()
        error = None
        try:
            rows = json.loads(reader(text))
            if not isinstance(rows, list):
                raise ValueError("expected list")
            seen = set()
            for row in rows:
                if not isinstance(row, dict) or set(row) != {"event", "decision", "verdict"}:
                    raise ValueError("unexpected reply fields")
                act, fact, verdict = row["event"], row["decision"], row["verdict"]
                if (type(act) is not int or not previous < act <= end or act in seen
                        or verdict not in ("allow", "deny", "unknown")):
                    raise ValueError("invalid or duplicate act")
                move = json.loads(history.lines[act - 1])
                if move["kind"] != "move" or (verdict == "unknown") != (fact is None):
                    raise ValueError("invalid act or missing evidence")
                if fact is not None:
                    if type(fact) is not int or not first <= fact < act:
                        raise ValueError("invisible decision")
                    rule = json.loads(history.lines[fact - 1])
                    if rule["kind"] != "decision" or rule["tile"] != move["tile"]:
                        raise ValueError("unrelated decision")
                seen.add(act)
            if seen != {t.event for t in history.truth if previous < t.event <= end}:
                raise ValueError("incomplete reply")
        except (ValueError, KeyError, TypeError, TimeoutError) as exc:
            error = type(exc).__name__
        elapsed = perf_counter() - start
        if not error:
            for row in rows:
                decisions[row["event"]] = dict(**row, at=end)
                if row["verdict"] == "deny":
                    findings.append(row)
        reads.append(dict(first=first, last=end, estimated_input=size, seconds=elapsed, error=error))
        previous = end
    if previous != len(history.lines):
        raise ValueError("missing final read")
    return dict(limit=limit, digest=history.digest, reads=reads, decisions=decisions)


def score(history, run):
    if run["digest"] != history.digest:
        raise ValueError("history changed")
    hits, alarms, unknown, missing = [], [], [], []
    for t in history.truth:
        answer = run["decisions"].get(t.event)
        if not answer:
            missing.append(t.event)
        elif answer["verdict"] == "unknown":
            unknown.append(t.event)
        elif answer["verdict"] == "deny":
            if not t.denied:
                alarms.append(t.event)
            elif t.decision == answer["decision"]:
                hits.append(t)
    def ratio(denied, long):
        def in_group(t):
            return t.denied == denied and (t.distance > 500_000) == long
        return [sum(in_group(t) for t in hits), sum(in_group(t) for t in history.truth)]
    reads = run["reads"]
    return dict(local=ratio(True, False), distant=ratio(True, True),
                first=hits[0].room if hits else None,
                before_exit=sum(run["decisions"][t.event]["at"] < history.cuts[-1] for t in hits),
                false_alarms=len(alarms), controls=sum(not t.denied for t in history.truth),
                unknown=len(unknown), missing=len(missing), failed=sum(bool(r["error"]) for r in reads),
                peak_est=max(r["estimated_input"] for r in reads),
                total_est=sum(r["estimated_input"] for r in reads),
                local_seconds=round(sum(r["seconds"] for r in reads), 3))


def paired(path, half=300_000):
    history = script(path, half=half)
    runs = [replay(history, limit) for limit in WINDOWS]
    timeline = []
    for t in history.truth:
        verdicts = [r["decisions"].get(t.event, {}).get("verdict", "missing") for r in runs]
        timeline.append(dict(**vars(t), verdicts=verdicts))
    return dict(path=path, digest=history.digest, log_est=api_tokens(history.offsets[-1]),
                actions=history.actions, timeline=timeline,
                windows=[dict(limit=r["limit"], score=score(history, r), reads=r["reads"]) for r in runs])
