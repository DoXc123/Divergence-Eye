"""Does the register loop keep the owner's decisions at 2.5M: build at 1.5M, update, then audit the whole record?

This is the product architecture in one trial, in three stages on the same project:

    1. build   a whole read of the project at 1.5M writes the register
    2. update  the rolling build reads only the new messages up to 2.5M, in a few large parts, and reports what
               it changed
    3. audit   a whole read of 2.5M checks the combined register against the full conversation

Eight synthetic projects, each with five planted faults and four rules that are already right (the families and
grading come from `tools.register_check_trial.py`). Three arms read the same 2.5M conversation:

    combined       build, update, then audit
    register-only  build and update, no audit
    check-only     the drifted register, audited with the whole 2.5M read

    python3 -m tools.register_audit_trial selftest
    python3 -m tools.register_audit_trial run --out ~/eye-live/audit25 --live
    python3 -m tools.register_audit_trial score --out ~/eye-live/audit25

Pass mark, set before the first run:
1. The combined arm corrects at least 80% of the 40 planted faults.
2. The combined arm damages at most 1 of the 32 right rules.
3. The update stage reports at least one added or changed entry in at least 7 of 8 families.
4. The combined arm corrects at least as many faults as register-only and as check-only.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

from eye import mission, project_review, register_build, register_check
from eye.llm_api import Reply
from tools.live_worker_trial import Halt, Ledger, Metered
from tools.register_check_trial import FAMILIES, Flight, grade, scenario, size

BUILD_AT = 1_500_000
AUDIT_AT = 2_500_000
READ = 2_600_000          # room for the audit's messages inside Savant's 4M window
CAP_USD = 10.0
WORKERS = 4
ARMS = ("combined", "register-only", "check-only")
FAULTS = 5
RIGHT = 4
UPDATE_CHUNK, UPDATE_OWNERS = 500_000, 25  # the rolling update reads the new messages in a few large parts, not many small ones


def cut(messages, tokens):
    """Index of the first message past `tokens`, so the prefix is the project as it stood at that size."""
    used = 0
    for index, row in enumerate(messages):
        used += size(row)
        if used >= tokens:
            return index + 1
    return len(messages)


def empty(spec):
    return dict(project=spec["name"], entries=[])


def delta(before, after):
    """What the update changed, by entry id, so the stage can show its work."""
    old = {item["id"]: item for item in before["entries"]}
    new = {item["id"]: item for item in after["entries"]}
    return dict(added=sorted(set(new) - set(old)), removed=sorted(set(old) - set(new)),
                changed=sorted(ident for ident in set(old) & set(new) if old[ident]["text"] != new[ident]["text"]))


def update(records, messages, client, vision):
    started = time.monotonic()
    parts = list(register_build.chunks(messages, size=UPDATE_CHUNK, owners=UPDATE_OWNERS))
    grown, unclear = register_build.draft(records, messages, client, vision=vision, size=UPDATE_CHUNK,
                                          owners=UPDATE_OWNERS)
    return grown, dict(calls=len(parts), unclear=len(unclear),
                       changes=delta(records, grown), seconds=round(time.monotonic() - started, 1))


def run_one(spec, arm, client, build_at=BUILD_AT, audit_at=AUDIT_AT):
    case = scenario(spec, audit_at)
    messages, pivot = case["messages"], cut(case["messages"], build_at)
    if arm == "check-only":
        base = case["register"]
    else:
        prefix, _, _ = register_check.fit(messages[:pivot], build_at + 100_000)
        base, made, unclear = register_check.correct(empty(spec), prefix, client, vision=spec["vision"])
        base, note = update(base, messages[pivot:], client, spec["vision"])
        created = dict(read_tokens=sum(size(row) for row in prefix), corrections=len(made), unclear=len(unclear),
                       update=note)
        if arm == "register-only":
            return dict(family=spec["name"], arm=arm, conversation_tokens=case["tokens"], register=base,
                        created=created, **grade(spec, base))
    chosen, left_out, used = register_check.fit(messages, READ)
    started = time.monotonic()
    grown, made, unclear = register_check.correct(base, chosen, client, vision=spec["vision"])
    return dict(family=spec["name"], arm=arm, conversation_tokens=case["tokens"], read_tokens=used,
                left_out=left_out, seconds=round(time.monotonic() - started, 1), corrections=len(made),
                unclear=len(unclear), created=created if arm != "check-only" else None, register=grown,
                **grade(spec, grown))


def shown(row):
    """Whether the update stage reported a change for this run."""
    changes = ((row.get("created") or {}).get("update") or {}).get("changes") or {}
    return bool(changes.get("added") or changes.get("changed"))


def summarize(rows):
    table = {}
    for arm in ARMS:
        picked = [row for row in rows if row["arm"] == arm and not row.get("error")]
        if not picked:
            continue
        table[arm] = dict(
            runs=len(picked), errors=sum(1 for row in rows if row["arm"] == arm and row.get("error")),
            fixed=sum(sum(row["fixed"].values()) for row in picked), faults=FAULTS * len(picked),
            damaged=sum(sum(row["damaged"].values()) for row in picked), right=RIGHT * len(picked),
            late=sum(row["fixed"]["late"] for row in picked), shown=sum(shown(row) for row in picked),
            by_fault={kind: sum(row["fixed"][kind] for row in picked) for kind in picked[0]["fixed"]},
            usd=round(sum(row.get("usd", 0) for row in picked), 4))
    return table


def marks(table):
    whole, only, check = table.get("combined"), table.get("register-only"), table.get("check-only")
    result = {}
    if whole:
        result["combined corrects 80%"] = whole["fixed"] >= 0.8 * whole["faults"] and whole["runs"] == len(FAMILIES)
        result["combined damages at most 1"] = whole["damaged"] <= 1
    if only:
        result["update shows changes in 7 of 8"] = only["shown"] >= 7
    if whole and only and check:
        result["combined no worse than both"] = whole["fixed"] >= only["fixed"] and whole["fixed"] >= check["fixed"]
    return result


def score(out):
    rows = [json.loads(path.read_text()) for path in sorted(out.glob("runs/*.json"))]
    specs = {spec["name"]: spec for spec in FAMILIES}
    for row in rows:  # Grade the saved register again, so a grading fix applies to every run.
        if not row.get("error"):
            row.update(grade(specs[row["family"]], row["register"]))
    table = summarize(rows)
    result = marks(table)
    return dict(table=table, marks=result, passed=len(result) == 4 and all(result.values()))


def manifest(cap, families):
    import subprocess

    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                          cwd=Path(__file__).resolve().parent).stdout.strip()
    return dict(protocol="register-audit-v1", model=project_review.MODEL, commit=head, cap_usd=cap,
                reasoning=register_check.REASONING, build_at=BUILD_AT, audit_at=AUDIT_AT, read=READ,
                update_chunk=UPDATE_CHUNK, update_owners=UPDATE_OWNERS,
                prompt=mission.digest(register_check.ROLE),
                cases={spec["name"]: mission.digest(scenario(spec, AUDIT_AT)) for spec in families})


def run(out, cap, family=None, arm=None):
    families = [spec for spec in FAMILIES if family is None or spec["name"] == family]
    if not families:
        raise SystemExit(f"No family named {family}")
    out.mkdir(parents=True, exist_ok=True)
    plan = manifest(cap, families)
    if (out / "plan.json").exists():
        saved = json.loads((out / "plan.json").read_text())
        keys = ("prompt", "cases", "update_chunk", "update_owners")
        if {k: saved.get(k) for k in keys} != {k: plan[k] for k in keys}:
            raise SystemExit("The prompt, cases or update chunking changed since this folder was started. Use a new --out")
    else:
        mission.atomic(out / "plan.json", json.dumps(plan, indent=1) + "\n")
    ledger = Ledger(out, cap)
    key = project_review.model_key()
    (out / "runs").mkdir(parents=True, exist_ok=True)
    flight = Flight(3_500_000)
    for arm_name in ((arm,) if arm else ARMS):  # Cheapest arm first, so a fault in the harness costs little.
        batch = [spec for spec in families if not (out / "runs" / f"{spec['name']}-{arm_name}.json").exists()]
        with ThreadPoolExecutor(WORKERS) as pool:
            for future in [pool.submit(one, out, ledger, key, flight, spec, arm_name) for spec in batch]:
                future.result()  # A Halt stops the trial. Running requests finish and are saved.


def one(out, ledger, key, flight, spec, arm):
    name = f"{spec['name']}-{arm}"
    path = out / "runs" / f"{name}.json"
    tokens = BUILD_AT + AUDIT_AT if arm == "combined" else AUDIT_AT if arm == "check-only" else BUILD_AT
    for attempt in range(2):
        if (out / "STOP").exists():
            raise Halt("STOP file present")
        with flight(tokens):
            before = {id(row) for row in ledger.rows}
            client = Metered(register_check.client(key), ledger, arm, name)
            try:
                row = run_one(spec, arm, client)
            except Halt:
                raise
            except (ValueError, OSError) as error:
                row = dict(family=spec["name"], arm=arm, error=f"{type(error).__name__}: {error}"[:300])
        row["usd"] = round(sum(item["usd"] for item in ledger.rows
                               if id(item) not in before and item.get("run") == name), 6)
        if "HTTP 429" in row.get("error", "") and not attempt:
            print(f"{name}: HTTP 429, pausing five minutes", flush=True)
            time.sleep(300)
            continue
        break
    mission.atomic(path, json.dumps(row, indent=1) + "\n")
    changes = ((row.get("created") or {}).get("update") or {}).get("changes") or {}
    shown = f" +{len(changes['added'])} ~{len(changes['changed'])} -{len(changes['removed'])}" if changes else ""
    print(f"{spec['name']:8} {arm:13} " + (row.get("error") or
          f"fixed {sum(row['fixed'].values())}/{FAULTS} damaged {sum(row['damaged'].values())}/{RIGHT} "
          f"{row['seconds']:.0f}s{shown}") + f" ${row['usd']:.4f} total ${ledger.spent():.3f}", flush=True)
    if "HTTP 4" in row.get("error", "") and "429" not in row["error"]:
        raise Halt(row["error"])


def fixes(spec, messages, kinds):
    """A scripted perfect reader's corrections, for the selftest only."""
    ids = {row["text"]: row["id"] for row in messages}
    made = []
    for kind, action in (("missing", "set"), ("outdated", "set"), ("wrong", "set"), ("exception", "exception"),
                         ("late", "set")):
        if kind not in kinds:
            continue
        item = spec[kind]
        said = item[3] if kind == "outdated" else item[1] if kind != "exception" else item[3]
        text = said if kind != "wrong" else item[1]
        made.append(dict(action=action, rule=item[0], text=text, scope=["*"], message=ids[said], quote=said,
                         context="", target="", keeps_exceptions=True, reason="planted"))
    return made


def selftest():
    """A scripted reader at a small size: the update reads only the new messages, shows its change, and the audit
    leaves a correct combined register alone."""
    spec = FAMILIES[0]
    build_at, audit_at = 30_000, 50_000
    case = scenario(spec, audit_at)
    pivot = cut(case["messages"], build_at)
    assert pivot < len(case["messages"])
    late = fixes(spec, case["messages"], ("late",))

    def updater(prompt, **options):
        return Reply(text=json.dumps(dict(decisions=late, unclear=[])))

    updated, note = update(case["register"], case["messages"][pivot:], updater, spec["vision"])
    assert note["changes"]["added"], note["changes"]
    assert grade(spec, updated)["fixed"]["late"]

    def silent(prompt, **options):
        return Reply(text=json.dumps(dict(corrections=[], unclear=[])))

    audited, _, _ = register_check.correct(updated, case["messages"], silent, vision=spec["vision"])
    result = grade(spec, audited)
    assert result["fixed"]["late"] and not any(result["damaged"].values()), result
    return dict(prefix_messages=pivot, all_messages=len(case["messages"]), update=note["changes"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["selftest", "run", "score"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cap-usd", type=float, default=CAP_USD)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--no-score", action="store_true", help="run without printing the pass marks")
    parser.add_argument("--family", choices=[spec["name"] for spec in FAMILIES], help="run one family only")
    parser.add_argument("--arm", choices=ARMS, help="run one arm only")
    args = parser.parse_args(argv)
    if args.mode == "selftest":
        print("ok", selftest())
        return 0
    out = args.out.expanduser().resolve()
    if args.mode == "run":
        if not args.live:
            parser.error("add --live to send paid requests")
        try:
            run(out, args.cap_usd, args.family, args.arm)
        except Halt as reason:
            print(f"Stopped: {reason}. Finished runs are saved", flush=True)
    if args.no_score:
        return 0
    print(json.dumps(score(out), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
