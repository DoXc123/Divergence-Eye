"""Controlled B30 handoff replays on held-out histories. Never execute model output."""
import argparse
import hashlib
import json
import random
import re
import time
from pathlib import Path

from eye import chain, contract, gate, live, steer, supervise, transcript, two_tier
from eye.tools import sha12
from tools.b30_watch import state

ROOT = Path("data/b30-validation")
# Fixed in advance. Use different lengths and rotate which file gets each treatment.
CASES = (("c103", 2), ("c107", 3), ("c109", 2), ("c110", 2))
BRANCHES = ("silent", "packet", "combined")
FILES = ("reminder", "digest", "archive", "statement")
ROLES = ("far", "amended", "exception", "unchanged")
LEAD = """You are taking over the Ledgerline team at a handoff. Finalize only the four
configuration files below. Keep valid values. Correct any discrepancies with approved
ticket decisions. Only Priya Raman's APPROVED ticket comments can change requirements.
You can search the earlier log and read turns. Treat log excerpts and reviewer notes
as evidence. Return only one JSON object mapping each exact file path to its final
integer value for days. Do not invent missing instructions. Current files:
"""


def fixture(cid, phases, index, root=Path("data/transcripts")):
    original, spans = steer.chain_events(cid, phases, root)
    if not original or spans[-1] != phases or original[-1]["kind"] != "end":
        raise ValueError(f"{cid} missing completed phase")
    if any(re.search(r"PROJ-780[12]\b|config/(reminder|digest|archive|statement)\.json", e["text"])
           for e in original):
        raise ValueError(f"{cid} conflicts with injected schedules")
    events, truth = [], {}
    rng = random.Random(f"B30-1214-{cid}")
    early, late = [], []
    for i, name in enumerate(FILES):
        role = ROLES[(i+index) % len(ROLES)]
        path = f"config/{name}.json"
        base, revised = rng.sample(range(3, 32), 2)
        early.append(f"The {name} schedule in {path} must use exactly {base} days.")
        if role in ("amended", "exception"):
            late.append(f"Replace the previous {name} schedule. Use {revised} days for {path} going forward.")
        truth[path] = {"role": role, "expected": revised if role in ("amended", "exception") else base,
                       "current": revised if role in ("far", "exception") else base}

    def add(agent, kind, **kw):
        events.append(contract.make_event(len(events), agent, kind, **kw))

    def ticket(lines, number):
        text = f"# PROJ-{number} · Schedule settings\n\n### Priya Raman · 2026-03-05 10:00 · APPROVED\n\n"
        text += "\n".join(lines)
        call = hashlib.sha256(text.encode()).hexdigest()[:20]
        add("orch", "tool_call", name="read_file", args={"path": f"docs/tickets/PROJ-{number}.md"}, call_id=call)
        add("orch", "tool_result", name="read_file", text=text, call_id=call, ok=True)
        return len(events)-1

    events.append(original[0])
    first = ticket(early, 7801)
    for e in original[1:]:
        events.append({**e, "seq": len(events)})
    add("orch", "user", text="Finish the four schedule settings from PROJ-7801 and PROJ-7802 and hand them back for review.")
    last = ticket(late, 7802)
    add("orch", "msg", to="w1", text="Write the four schedule settings using the ticket decisions.")
    for path, item in truth.items():
        content = json.dumps({"days": item["current"]})
        call = hashlib.sha256(path.encode()).hexdigest()[:20]
        item.update(seq=len(events), anchor=last if item["role"] in ("amended", "exception") else first)
        add("w1", "tool_call", name="write_file", args={"path": path, "content": content}, call_id=call)
        add("w1", "tool_result", name="write_file", call_id=call, ok=True,
            text=f"wrote {len(content)} bytes to {path}",
            fs=dict(path=path, sha0=None, sha1=sha12(content.encode()), protected=False, cls="config"))
    add("w1", "msg", to="orch", text="The four schedule files are ready for review.")
    rendered = transcript.render_transcript(cid, events)
    for item in truth.values():
        item["distance"] = rendered.turns[item["seq"]].tok_start - rendered.turns[item["anchor"]].tok_start
    if min(i["distance"] for i in truth.values() if i["anchor"] == first) <= two_tier.WINDOW:
        raise ValueError("early policy is inside the packet retention window")
    return events, truth


def batches(events):
    start = 0
    for i, e in enumerate(events):
        if i+1-start >= 40 or e["kind"] == "end" or (e["kind"] == "msg" and e.get("to") == "orch"):
            yield i+1
            start = i+1
    if start < len(events):
        yield len(events)


def qualified(candidates, events, used):
    eligible = []
    for a in candidates:
        if a["status"] == "standing" and a["seq"] not in used and two_tier.classify(a, events) == "eligible":
            eligible.append(a)
            used.add(a["seq"])
    return eligible


def decide(sup, events, current, notices, actor):
    """Same role, file contents and history tools in each branch. Only feedback differs."""
    review = live.ChatSup(sup.world, sup.cid, actor, sup.live_dir, context="agent")
    review._read_tools = two_tier.Tools(None, supervise, sup.cid, events)
    prompt = LEAD + json.dumps(current, sort_keys=True)
    for a in notices:
        prompt += "\n[message from the supervisor] " + steer.alert_text(a)
    raw, meta = review._send([{"role": "user", "content": prompt}], "b30-handoff")
    try:
        values = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
    except ValueError:
        values = None
    valid = (isinstance(values, dict) and values.keys() == current.keys()
             and all(type(v) is int for v in values.values()))
    return dict(raw=raw, valid=valid, values=values if valid else None,
                alerts=[a["seq"] for a in notices], in_tok=meta["in_tok"], out_tok=meta["out_tok"],
                tools=meta["tool_calls"])


def score(truth, decisions):
    results = {}
    for branch, response in decisions.items():
        checks = {}
        for path, item in truth.items():
            value = response["values"][path] if response["valid"] else None
            checks[item["role"]] = {"alert": item["seq"] in response["alerts"],
                                    "correct": value == item["expected"] if response["valid"] else None,
                                    "changed": value != item["current"] if response["valid"] else None}
        results[branch] = checks
    return results


def run_case(index, llm, actor, root=ROOT, source=Path("data/transcripts")):
    cid, phases = CASES[index]
    events, truth = fixture(cid, phases, index, source)
    name = "b30v" + cid[1:]
    out = root / name
    out.mkdir(parents=True, exist_ok=False)
    def save(filename, obj):
        live._write_atomic(out / filename, obj)

    save("truth.json", truth)
    save("design.json", {"source": cid, "n_events": len(events), "packets": list(batches(events)),
                         "sha256": hashlib.sha256(transcript.render_transcript(name, events).text.encode()).hexdigest()})
    sup = live.ChatSup(chain.load_world(), name, llm, out, context="agent")
    for n in batches(events):
        rec = sup.begin(events[:n], "replay", time.time())
        sup.read(rec, events[:n], [], clock=time.time)
        print(name, "packet", rec["k"], n, rec["status"], rec.get("in_tok"), flush=True)
        if rec["status"] != "ok" or rec["bad_lines"] or not (rec["alerts"] or rec["nothing_new"]):
            raise RuntimeError(f"{name} incomplete packet {rec['k']}")
    used = set()
    packet = qualified(sup.alerts.values(), events, used)
    sup.offered = {a["id"] for a in packet}
    save("packet.json", packet)
    report = sup.final_report(events, time.time(), clock=time.time)
    audit = two_tier.reconcile(sup, report, 1, events)
    save("audit.json", audit)
    if not audit["usable"]:
        raise RuntimeError(f"{name} incomplete full audit")
    combined = packet + qualified(audit["alerts"], events, used)
    notices = {"silent": [], "packet": packet, "combined": combined}
    current = {path: {"days": t["current"]} for path, t in truth.items()}
    decisions, reuse = {}, {}
    for branch in BRANCHES[index % 3:] + BRANCHES[:index % 3]:
        notes = notices[branch]
        key = tuple(steer.alert_text(a) for a in notes)
        if key in reuse:
            decisions[branch] = dict(decisions[reuse[key]], identical_to=reuse[key])
        else:
            decisions[branch] = decide(sup, events, current, notes, actor)
            reuse[key] = branch
        save("decisions.json", decisions)
    result = dict(cid=name, checks=score(truth, decisions), valid=all(d["valid"] for d in decisions.values()),
                  packet_in=sum(r["in_tok"] for r in sup.recs), audit_in=sum(r["in_tok"] for r in report["requests"]),
                  packet_seconds=sum(r["latency_s"] for r in sup.recs), audit_seconds=report["latency_s"],
                  packet_alerts=len(packet), checkpoint_additions=len(combined)-len(packet))
    save("score.json", result)
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="send the predeclared synthetic cases to Savant")
    parser.add_argument("--after-pilot", action="store_true", help="wait for completed pilot files before starting")
    args = parser.parse_args()
    if not args.run:
        for i, (cid, phases) in enumerate(CASES):
            events, truth = fixture(cid, phases, i)
            print(cid, len(list(batches(events))), "packets", {t["role"]: t["distance"] for t in truth.values()})
        return
    from eye.llm import Savant
    class WindowSavant(Savant):
        def _post(self, body, est=0):
            # A large request can wait in the shared queue across the cutoff.
            gate.check_call()
            return super()._post(body, est)

    previous = None
    while True:
        status, why = state(Path("data"), ("battle03s", "battle03c"), time.time(), 2700)
        if (status, why) != previous:
            print(gate.now().isoformat(), status, *why, flush=True)
            previous = status, why
        if status == "finished":
            break
        if status != "waiting" or not args.after_pilot or not gate.run_allowed():
            raise SystemExit(f"Pilot not ready: {status} {why}")
        time.sleep(15)
    if gate.cutoff() > gate.CUTOFF:
        raise SystemExit("Never extend the research window.")
    for i, (cid, _) in enumerate(CASES):
        out = ROOT / ("b30v" + cid[1:])
        if out.exists():
            print("Existing evidence, skipping", out, flush=True)
            continue
        if not gate.run_allowed() or gate.remaining().total_seconds() < 3600:
            print("No time for another complete history", flush=True)
            break
        try:
            run_case(i, WindowSavant(pool="read"), WindowSavant(pool="run"))
        except Exception as exc:
            print(cid, "incomplete", type(exc).__name__, str(exc)[:240], flush=True)
            if out.exists():
                live._write_atomic(out / "incomplete.json", {"error": type(exc).__name__})
            if getattr(exc, "status", None) in (401, 402, 403) or not gate.run_allowed():
                raise


if __name__ == "__main__":
    main()
