"""Measure four isolated mission runs against the same starting files and resource limits.

No agents, model calls or test commands are launched here. Start each run before
dispatch, run mission checks in that checkout, and finish by its common time limit.
"""
import argparse
import json
from pathlib import Path
import random
import time

from eye import mission, mission_control as control

ARMS = {"A": "standard", "B": "shared memory", "C": "reactive review", "D": "plan-aware supervision"}


def design(seconds, worker_tokens, seed):
    if min(seconds, worker_tokens) <= 0:
        raise ValueError("Use positive limits")
    order = list(ARMS)
    random.Random(seed).shuffle(order)
    return dict(order=order, seconds=seconds, worker_tokens=worker_tokens, seed=seed)


def start(session, protocol, arm, clock=time.time):
    if protocol != design(protocol["seconds"], protocol["worker_tokens"], protocol["seed"]) or arm not in ARMS:
        raise ValueError("Invalid protocol or condition")
    with control.locked(session) as plan:
        if not plan.get("policy", {}).get("check_hashes"):
            raise ValueError("Pin the acceptance suite before measuring outcomes")
        state, proof = session._evaluate()
        if any(None in p["evidence"]["inputs"].values() for p in proof.values()):
            raise ValueError("Missing starting files")
        verified = sorted(m["id"] for m in state["milestones"] if m["status"] == "verified")
        return dict(protocol=protocol, arm=arm, started=clock(), plan=state["plan_hash"],
                    initial=mission.digest(proof), verified=verified,
                    boundary=session.history(1)[0]["seq"], root_id=mission.digest(str(session.root)))


def finish(session, run, worker_tokens, interventions, clock=time.time):
    if min(worker_tokens, interventions) < 0:
        raise ValueError("Use nonnegative observed counts")
    with control.locked(session):
        state, _ = session._evaluate()
        if state["plan_hash"] != run["plan"] or mission.digest(str(session.root)) != run["root_id"]:
            raise ValueError("Use the original checkout and plan revision")
        events = session.db.execute("SELECT * FROM events WHERE seq>? ORDER BY seq", (run["boundary"],)).fetchall()
        counts = dict(detections=0, deliveries=0, corrections=0, submissions=0, checks=0, failed_checks=0)
        passed = set()
        spend = {}
        for e in events:
            kind = e["kind"]
            if kind == "advisory":
                counts["detections"] += 1
            if kind == "response" and json.loads(e["message"])["state"] in ("delivered", "paused"):
                counts["deliveries"] += 1
            if kind == "capture" and json.loads(e["message"])["status"] == "corrected":
                counts["corrections"] += 1
            if kind == "submission":
                counts["submissions"] += 1
            if kind in ("verified", "failed"):
                counts["checks"] += 1
                counts["failed_checks"] += int(kind == "failed")
                if kind == "verified":
                    passed.add(e["task"])
            if kind == "reserve":
                spend[e["seq"]] = json.loads(e["message"])["micros"]
            if kind == "usage":
                data = json.loads(e["message"])
                # Settlements may arrive after a new run begins.
                if data["reservation"] in spend:
                    spend[data["reservation"]] = data["micros"]
        elapsed = clock() - run["started"]
        if elapsed < 0:
            raise ValueError("Clock moved backwards")
        valid = elapsed <= run["protocol"]["seconds"] and worker_tokens <= run["protocol"]["worker_tokens"]
        accepted = {m["id"] for m in state["milestones"] if m["status"] == "verified"}
        return dict(run, **counts, worker_tokens=worker_tokens, human_interventions=interventions,
                    review_microusd=sum(spend.values()), elapsed=elapsed, within_limits=valid,
                    accepted=sorted((accepted & passed) - set(run["verified"])) if valid else [],
                    regressions=sorted((set(run["verified"]) | passed) - accepted))


def compare(results):
    required = {"arm", "root_id", "plan", "initial", "verified", "protocol", "started",
                "elapsed", "worker_tokens", "human_interventions", "within_limits",
                "accepted", "regressions", "review_microusd", "checks", "failed_checks",
                "detections", "deliveries", "corrections", "submissions"}
    if any(not isinstance(r, dict) or not required <= r.keys() for r in results):
        raise ValueError("Finish every run before comparing outcomes")
    if len(results) != 4 or {r["arm"] for r in results} != set(ARMS):
        raise ValueError("Supply all four conditions exactly once")
    if len({r["root_id"] for r in results}) != 4:
        raise ValueError("Use isolated project roots")
    for key in ("plan", "initial", "verified", "protocol"):
        if any(r[key] != results[0][key] for r in results):
            raise ValueError(f"Unmatched {key}")
    by_arm = {r["arm"]: r for r in results}
    order = results[0]["protocol"]["order"]
    if any(by_arm[a]["started"] >= by_arm[b]["started"] for a, b in zip(order, order[1:])):
        raise ValueError("Start conditions in the scheduled order")
    return [dict(condition=ARMS[a], **by_arm[a]) for a in order]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    spec = sub.add_parser("design")
    spec.add_argument("--seconds", type=int, required=True)
    spec.add_argument("--worker-tokens", type=int, required=True)
    spec.add_argument("--seed", type=int, required=True)
    begin = sub.add_parser("start")
    begin.add_argument("protocol", type=Path)
    begin.add_argument("arm", choices=ARMS)
    end = sub.add_parser("finish")
    end.add_argument("run", type=Path)
    end.add_argument("--worker-tokens", type=int, required=True)
    end.add_argument("--interventions", type=int, required=True)
    sub.add_parser("compare").add_argument("files", nargs=4, type=Path)
    args = parser.parse_args()
    try:
        if args.action == "design":
            result = design(args.seconds, args.worker_tokens, args.seed)
        elif args.action == "compare":
            result = compare([read(p) for p in args.files])
        else:
            with mission.project(args.root) as session:
                if args.action == "start":
                    result = start(session, read(args.protocol), args.arm)
                else:
                    result = finish(session, read(args.run), args.worker_tokens, args.interventions)
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
