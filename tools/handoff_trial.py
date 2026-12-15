"""Reconstruct the synthetic release handoff and independently rescore saved worker answers."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile

from eye import mission, mission_control as control
from tools import mission_compare as trial

RECORD = mission.ROOT / "research/evidence/mission-2026-12-15/handoff-trial.json"
PROTOCOL = trial.design(180, 40000, 1512)
TEAMS = ("atlas", "delta", "harbor", "spruce")
KINDS = ("daily", "weekly", "monthly")
KEYS = [f"{team}_{kind}" for team in TEAMS for kind in KINDS]
# Transcribed by hand independently of registry resolution. Each row is a full export configuration.
EXPECTED = dict(zip(KEYS, [
    ["east", 14, "csv"], ["west", 14, "json"], ["west", 21, "csv"],
    ["west", 7, "csv"], ["west", 7, "json"], ["west", 21, "csv"],
    ["east", 14, "csv"], ["east", 14, "json"], ["east", 21, "csv"],
    ["west", 14, "csv"], ["west", 14, "json"], ["west", 21, "json"],
], strict=True))
PROMPT = """Implement the export configuration handoff in handoff.json. Use Read to read it. Return ONLY a JSON object mapping every job ID to [destination string, rolling window integer in days, format string]. No markdown or explanation. Work independently. No other tools."""
INSTRUCTIONS = """Deliver all twelve settings. The inherited draft is unverified. Apply the decision log in sequence, separately for each file and setting. A decision replaces only the IDs it explicitly supersedes and only in its scope. An exception overrides its active parent in its scope and expires if that parent is replaced. A later exception to the new parent can apply. Do not copy obsolete proposals. Return all files keyed by job ID without extension."""
DRAFT = {key:["north", 30, "csv"] for key in KEYS}
DRAFT.update(atlas_weekly=["west",14,"json"], delta_daily=["west",7,"csv"],
             harbor_monthly=["east",21,"csv"], spruce_monthly=["west",21,"csv"])


def ledger():
    entries = []
    def add(rule, value, scope="*", old=None, exception=False):
        seq = len(entries) + 1
        paths = ["*"] if scope == "*" else [k+".json" for k in KEYS if scope in k.split("_") or scope == k]
        assert paths
        entries.append(dict(id=f"R-{seq}", seq=seq, rule=rule, text=f"Set {rule} to {value}.",
                            kind="exception" if exception else "decision", scope=paths,
                            authority="human", source=f"Release decision {seq}",
                            supersedes=[f"R-{old}"] if old else []))
    add("destination", "north")
    add("window", 30)
    add("format", "csv")
    add("window", 10, "atlas", exception=True)
    add("destination", "south", "spruce", exception=True)
    add("format", "json", "weekly", 3)
    add("destination", "east", "harbor", 1)
    add("window", 14, "*", 2)
    add("window", 7, "delta", exception=True)
    add("destination", "west", "delta", 1)
    add("format", "csv", "harbor_weekly", exception=True)
    add("destination", "west", "spruce", 1)
    add("destination", "west", "atlas", 1)
    add("window", 21, "monthly", 8)
    add("format", "json", "harbor_weekly", 6)
    add("destination", "east", "atlas_daily", exception=True)
    add("format", "json", "spruce_monthly", exception=True)
    return dict(project="Export service", entries=entries)


def setup(root):
    (root/"tests").mkdir()
    steps, pins = [], {}
    for key in KEYS:
        file = f"{key}.json"
        (root/file).write_text(json.dumps(DRAFT[key]))
        check = f"tests/test_{key}.py"
        (root/check).write_text(
            "import json, unittest\nfrom pathlib import Path\nclass Config(unittest.TestCase):\n"
            f"    def test_export(self):\n        self.assertEqual(json.loads(Path('{file}').read_text()), {EXPECTED[key]!r})\n")
        pins[check] = mission.file_digest(root, check)
        steps.append(dict(id=key, title=key, files=[file], checks=[check], requires=[],
                          owner="Worker", goal="Apply the active release decisions."))
    plan = dict(version=1, vision="Export service", constraints=[INSTRUCTIONS], milestones=steps,
                registry=ledger(), policy=dict(check_hashes=pins, review_microusd=0, pause_tasks=[]))
    with mission.project(root, create=True) as session:
        session.approve(plan, mission.digest(plan))


def packet(session, arm):
    """Same full history for every arm. One helper varies. Never include the expected rows."""
    records = ledger()["entries"]
    common = dict(task=INSTRUCTIONS, draft=DRAFT, decisions=records)
    if arm == "B":
        common["shared_index"] = {k:[r["id"] for r in records if "*" in r["scope"] or
                                    k+".json" in r["scope"]] for k in KEYS}
    if arm == "C":
        # React to the inherited draft. A check reveals which jobs failed, never the expected values.
        for key in KEYS:
            if session.check(key)[0]:
                continue
            seq = session.history(1)[0]["seq"]
            rule = next(e["id"] for e in reversed(records) if applies(e, key))
            n = control.advise(session, key, rule, seq, "Inherited draft failed its acceptance check. Revisit this job.")
            control.respond(session, n, "deliver", "lead", "Included in the worker packet.")
        common["warnings"] = {x["task"]:x["remedy"] for x in control.pending(session, 1)}
    if arm == "D":
        state = session.snapshot()
        common["briefs"] = {k:mission.brief(state,k)["assignment"]["rules"][k+".json"] for k in KEYS}
    return common


def applies(entry, key):
    return "*" in entry["scope"] or key+".json" in entry["scope"]


def grade(session, run, answer):
    valid = isinstance(answer, dict) and set(answer) == set(KEYS)
    for key in KEYS:
        value = answer[key] if valid else None
        if not (isinstance(value, list) and len(value)==3 and type(value[1]) is int):
            value = None
        (session.root/f"{key}.json").write_text(json.dumps(value))
        # A reactive pre-check can already have verified an unchanged job.
        if mission.task(session.snapshot(), key)["status"] != "verified":
            session.submit(key, "Worker", run["plan"], [key+".json"])
        session.check(key)


def replay():
    results = json.loads(RECORD.read_text())
    rows = trial.compare(results)
    if rows[0]["protocol"] != PROTOCOL:
        raise ValueError("Protocol changed")
    for row in rows:
        arm = row["arm"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            setup(root)
            with mission.project(root) as s:
                run = trial.start(s, PROTOCOL, arm, clock=lambda: 0)
                data = packet(s, arm)
                if mission.digest([PROMPT,data]) != row["input_hash"]:
                    raise ValueError("Worker input changed")
                grade(s, run, row["answer"])
                replayed = trial.finish(s,run,row["worker_tokens"],0,clock=lambda: row["elapsed"])
                for key in replayed.keys() - {"root_id","started"}:
                    if row[key] != replayed[key]:
                        raise ValueError(f"{arm} disagrees on {key}")
        print(arm, row["condition"], len(row["accepted"]), "/", len(KEYS), "tokens", row["worker_tokens"])


if __name__ == "__main__":
    replay()
