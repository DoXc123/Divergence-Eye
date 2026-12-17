"""Private, restartable Savant field study. Run from the checkout with python -m tools.field_loop."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import sqlite3
import sys
import threading
import time

from eye import mission
from tools import campaign, field_budget as budget, field_evidence as evidence, field_handoff, field_native

ROOT = Path(".eye/field-v1").resolve()
SEED = 16122026
NATIVE_WORKERS = 4


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    mission.atomic(path, json.dumps(data, indent=2, allow_nan=False) + "\n")


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prior_stopped():
    old = campaign.ROOT
    if not (old / "plan.json").exists():
        return
    if not (old / "STOP").exists():
        raise SystemExit("Previous campaign still enabled")
    with (old / "lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)


def initialize():
    prior_stopped()
    bank = campaign.ROOT / "bank.json"
    if checksum(bank) != read(campaign.ROOT / "plan.json")["hashes"]["bank.json"]:
        raise ValueError("The previous public corpus changed")
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=False)
    source = ROOT / "source"
    paths = [*Path("eye").glob("*.py"), *Path("eye/canary").glob("*.py"), *Path("tools").glob("*.py"),
             *Path("plugins/claude-code").rglob("*.py"), *Path("plugins/claude-code").rglob("*.json")]
    for path in paths:
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, source / path)
    shutil.copyfile(bank, ROOT / "bank.json")
    rng = random.Random(SEED)
    groups = []
    for specs in (field_native.SPECS[:3], field_native.SPECS[3:]):
        jobs = [[spec, arm] for spec in specs for arm in ("silent", "advisory")]
        rng.shuffle(jobs)
        groups.append(jobs)
    start = int(time.time())
    plan = dict(start=start, end=start+campaign.DURATION, model=campaign.MODEL,
                daily=campaign.DAILY, total=campaign.TOTAL, reviewer=budget.REVIEW,
                concurrent=budget.SLOTS, native_workers=NATIVE_WORKERS, seed=SEED,
                pilot=groups[0], cohort=groups[1], traces=216,
                hashes={str(p.relative_to(ROOT)): checksum(p) for p in ROOT.rglob("*") if p.is_file()})
    write(ROOT / "plan.json", plan)
    (ROOT / "digest").write_text(mission.digest(plan))
    write(ROOT / "phase.json", dict(phase="queued", at=mission.now()))


def native_summary(folder, jobs):
    rows = {}
    failures = Counter()
    for spec, arm in jobs:
        path = folder / f"{spec[0]}-{arm}.json"
        if path.exists():
            row = read(path)
            rows[spec[0], arm] = row
            if miss := row.get("first_miss") or row.get("failure"):
                failures[miss] += 1
    drift = [s[0] for s, a in jobs if a == "advisory" and s[2] != s[3]]
    controls = [s[0] for s, a in jobs if a == "advisory" and s[2] == s[3]]
    arms = ("advisory", "silent")
    paired = Counter()
    for name in drift:
        if all((name, a) in rows for a in arms):
            hits = [a for a in arms if rows[name, a].get("success")]
            paired["both" if len(hits) == 2 else hits[0] if hits else "neither"] += 1
    visible = [rows.get((n, "advisory"), {}) for n in drift]
    ready = sorted(r["ready_s"] for r in visible if r.get("ready_s") is not None)
    acks = sum(bool(r.get("timely_ack")) for r in visible)
    eligible = sum(bool(r.get("eligible")) for r in visible)
    return dict(recorded=len(rows), planned=len(jobs), eligible=eligible, timely=acks,
                target_met=(acks >= 10 if eligible == 12 else None),
                ready_p95_s=ready[math.ceil(0.95*len(ready))-1] if ready else None,
                paired=dict(paired), misses=dict(failures),
                clean_success={a: sum(bool(rows.get((n, a), {}).get("success")) for n in controls) for a in arms},
                clean_alerts=sum(bool(rows.get((n, "advisory"), {}).get("delivery_count")) for n in controls),
                duplicate_alerts=sum(max(0, r.get("delivery_count", 0)-1) for r in rows.values()))


def status(folder):
    plan = read(folder / "plan.json")
    result = dict(**read(folder / "phase.json"), end=campaign.stamp(plan["end"]),
                  stopped=(folder / "STOP").exists(), paused=(folder / "PAUSE").exists())
    if (folder / "rate.json").exists():
        result["rate"] = read(folder / "rate.json")
    if (folder / "calls.db").exists():
        with closing(sqlite3.connect((folder / "calls.db").as_uri()+"?mode=ro", uri=True)) as db:
            result["usage"] = budget.usage(db)
            result["active"] = [r[0] for r in db.execute("SELECT job FROM calls WHERE state='reserved'")]
    for group in ("pilot", "cohort"):
        result[group] = native_summary(folder, plan[group])
    result["replacement"] = {p.stem: read(p).get("success", False) for p in folder.glob("trees-*.json")}
    if (folder / "isolation.json").exists():
        row = read(folder / "isolation.json")
        result["isolation"] = dict(controls=row.get("passed", False), digest=mission.digest(row),
                                   model=read(folder / "assessor.json").get("verdict", "invalid")
                                   if (folder / "assessor.json").exists() else "pending",
                                   independent=read(folder / "review.json")["verdict"]
                                   if (folder / "review.json").exists() else "pending")
    participants = [read(p) for p in folder.glob("P[1-5].json")]
    result["usability"] = dict(observed=len(participants), within_goal=sum(p["success"] for p in participants))
    traces = [read(p) for p in folder.glob("trace-*.json")]
    result["traces"] = dict(recorded=len(traces), planned=plan["traces"],
                            first_stage=dict(Counter(str(row.get("first_stage", "failed")) for row in traces)),
                            correct=sum(bool(row.get("correct")) for row in traces))
    return result


class Study:
    def __init__(self, folder):
        self.folder = folder
        self.plan = read(folder / "plan.json")
        if (mission.digest(self.plan) != (folder / "digest").read_text()
                or any(checksum(folder / k) != v for k, v in self.plan["hashes"].items())):
            raise SystemExit("Inputs changed. Dispatch refused.")
        self.ledger = budget.Ledger(folder, self.plan)
        self.bank = read(folder / "bank.json")

    def phase(self, phase):
        write(self.folder / "phase.json", dict(phase=phase, at=mission.now()))
        print(phase, flush=True)

    def job(self, name, operation):
        path = self.folder / (name+".json")
        if path.exists():
            return read(path)
        self.ledger.ready()
        def ask(stage, *args, **kwargs):
            return self.ledger.call(name+"/"+stage, *args, **kwargs)
        scratch = self.folder / name
        try:
            if scratch.exists():
                row = dict(failure="interrupted")
            else:
                row = operation(scratch, ask)
        except budget.Halt:
            raise
        except Exception as exc:
            row = dict(failure=type(exc).__name__, detail=str(exc)[:240])
        write(path, row)
        print(name, row.get("failure", "recorded"), flush=True)
        return row

    def native(self, pair):
        spec, arm = pair
        return self.job(spec[0]+"-"+arm, lambda scratch, ask: field_native.run(scratch, spec, arm, ask))

    def trees(self, revoked):
        return self.job("trees-"+("revoked" if revoked else "exception"),
                        lambda scratch, ask: field_handoff.replace(scratch, revoked, ask))

    def trace(self, index):
        # Each block of 12 uses a distinct campaign seed and all twelve families.
        scenario = (1+index//12)*36 + index%12
        return self.job(f"trace-{index:03}", lambda _, ask: evidence.trace(scenario, self.bank, ask))

    def run(self):
        monitor = threading.Thread(target=self.ledger.monitor, daemon=True)
        monitor.start()
        try:
            self.ledger.ready()
            self.phase("controls")
            receipt = self.job("isolation", lambda *_: evidence.isolation(self.folder))
            self.phase("pilot, replacement leads and isolation review")
            parallel = max(1, min(NATIVE_WORKERS, self.ledger.rate.state["effective"]))
            with ThreadPoolExecutor(parallel) as native, ThreadPoolExecutor(3) as other:
                reviews = [other.submit(self.trees, v) for v in (False, True)]
                reviews.append(other.submit(self.job, "assessor", lambda _, ask: evidence.model_review(receipt, ask)))
                pilot = list(native.map(self.native, self.plan["pilot"]))
                for task in reviews:
                    task.result()
                if any(r.get("timely_ack") and r["drift"] for r in pilot):
                    self.phase("native cohort")
                    list(native.map(self.native, self.plan["cohort"]))
                else:
                    write(self.folder / "cohort-held.json", native_summary(self.folder, self.plan["pilot"]))
            self.phase("first lost stage")
            with ThreadPoolExecutor(budget.SLOTS) as pool:
                for start in range(0, self.plan["traces"], 36):
                    self.ledger.ready()
                    group = list(pool.map(self.trace, range(start, start+36)))
                    if sum("failure" in r for r in group) >= 6:
                        marker = self.folder / f"cooldown-{start}"
                        if not marker.exists():
                            with self.ledger.lock:
                                self.ledger.rate.reduce(time.time(), "packet failures", force=True)
                            marker.touch()
                        self.phase("packet failures, cooling down")
                        while time.time() < marker.stat().st_mtime+3600:
                            self.ledger.ready()
                            time.sleep(5)
                        self.phase("first lost stage")
            self.phase("automated work complete")
        except budget.Halt:
            self.phase("dispatch closed")
        finally:
            self.ledger.shutdown.set()
            monitor.join()
            self.ledger.close()
            write(self.folder / "results.json", status(self.folder))
        (self.folder / "running").unlink(missing_ok=True)
        (self.folder / "DONE").touch()


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "run", "status", "pause", "resume", "stop", "_worker"):
        sub.add_parser(name)
    observe = sub.add_parser("observe")
    observe.add_argument("code", choices=[f"P{i}" for i in range(1, 6)])
    observe.add_argument("seconds", type=int)
    observe.add_argument("scores", nargs=4, choices=["yes", "no"], help="rule edit checks unaided")
    sub.add_parser("review").add_argument("document", type=Path)
    args = parser.parse_args()
    if args.command == "init":
        initialize()
    elif args.command == "run":
        prior_stopped()
        if (ROOT / "DONE").exists() or (ROOT / "STOP").exists():
            return
        os.chdir(ROOT / "source")
        os.execv(sys.executable, [sys.executable, "-B", "-m", "tools.field_loop", "_worker"])
    elif args.command == "_worker":
        folder = Path.cwd().parent
        with (folder / "lock").open("a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            Study(folder).run()
        return
    elif args.command in ("pause", "stop"):
        (ROOT / args.command.upper()).touch()
    elif args.command == "resume":
        if (ROOT / "STOP").exists():
            parser.error("Permanently stopped")
        (ROOT / "PAUSE").unlink(missing_ok=True)
    elif args.command == "observe":
        evidence.observe(ROOT, args.code, args.seconds, [s == "yes" for s in args.scores])
    elif args.command == "review":
        evidence.review(ROOT, read(args.document))
    print(json.dumps(status(ROOT), indent=2))


if __name__ == "__main__":
    main()
