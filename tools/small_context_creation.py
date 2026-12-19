"""Create registers from nothing with a 200K and a 32K context, on projects a whole read has already finished.

The plan and marks are in research/evidence/small-context-creation-2026-12-19/PLAN.md.

    python3 -m tools.small_context_creation run --live --arms short-32k
    python3 -m tools.small_context_creation score
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

from eye import mission, project_review, register_build, register_check
from tools import cold_review
from tools import register_lifecycle_trial as trial
from tools.headline_stats import sign_test
from tools.live_worker_trial import Halt, Metered

DATA = Path(__file__).resolve().parents[1] / "research/evidence/small-context-creation-2026-12-19"
ARMS, CAP_USD = {"short-200k": (trial.PART, trial.FOUND), "short-32k": (20_000, 5_000)}, 4.0


def build(case, client, part_tokens, found_tokens):
    """The lifecycle trial's windowed reader, with its two budgets as arguments."""
    messages, book = case["messages"], trial.empty(case)
    index, largest = trial.Index(messages), 0
    for part in trial.parts(messages, 0, len(messages), part_tokens):
        owners = [dict(id=messages[i]["id"], text=messages[i]["text"]) for i in part if messages[i]["who"] == "owner"]
        packet = dict(register=register_build.current(book), owner_messages=owners)
        reply = client([dict(role="system", content=trial.SEARCH_ROLE), dict(role="user", content=mission.canonical(packet))],
                       response_format=trial.search_format())
        queries = [str(item)[:200] for item in project_review.model_json(reply.text).get("queries", [])]
        earlier, _ = index.find(queries, part[0], found_tokens)
        shown = [messages[i] for i in earlier + part]
        largest = max(largest, sum(map(trial.size, shown)))
        book, _, _ = register_check.correct(book, shown, client, vision=f"{case['vision']}. {trial.WINDOW_NOTE}")
    return book, largest


def run(arms, workers):
    (DATA / "runs").mkdir(parents=True, exist_ok=True)
    cases = {family: cold_review.fresh(family) for family in cold_review.FAMILIES}
    note = dict(model=project_review.MODEL, seed=cold_review.SEED, marks=mission.digest((DATA / "PLAN.md").read_text()),
                prompts=mission.digest([register_check.ROLE, trial.SEARCH_ROLE, trial.WINDOW_NOTE]),
                cases={family: mission.digest(case) for family, case in cases.items()})
    if (DATA / "plan.json").exists():
        if {key: value for key, value in json.loads((DATA / "plan.json").read_text()).items() if key != "at"} != note:
            raise SystemExit("The plan, prompts or cases changed since the first call")
    else:
        mission.atomic(DATA / "plan.json", json.dumps(dict(note, at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), indent=1) + "\n")
    ledger, key = cold_review.Budget(DATA, CAP_USD), project_review.model_key()

    def one(family, arm):
        path, name, began, error = DATA / "runs" / f"{family}-{arm}.json", f"{family}-{arm}", time.monotonic(), ""
        if path.exists():
            return
        case, book, largest = cases[family], trial.empty(cases[family]), 0
        try:
            book, largest = build(case, cold_review.Patient(Metered(trial.savant(key), ledger, arm, name)), *ARMS[arm])
        except Halt:
            raise
        except (ValueError, OSError) as failure:
            error = f"{type(failure).__name__}: {failure}"[:200]
        calls = [call for call in list(ledger.rows) if call["run"] == name and call["state"] != "429"]
        row = dict(error=error, register=book, seconds=round(time.monotonic() - began, 1), requests=len(calls),
                   usd=round(sum(call["usd"] for call in calls), 4), input_tokens=sum(call["input"] for call in calls),
                   largest_shown=largest)
        mission.atomic(path, json.dumps(row) + "\n")
        mark = trial.grade(case, book, len(case["messages"]))
        print(name, error or f"right {mark['right']}/10 invented {mark['invented']}", f"{row['seconds']:.0f}s ${row['usd']:.3f}",
              flush=True)

    with ThreadPoolExecutor(workers) as pool:
        for job in [pool.submit(one, family, arm) for arm in arms for family in cases]:
            job.result()


def score():
    table, right = {}, {}
    for arm in ("whole", *ARMS):
        rows = []
        for family in cold_review.FAMILIES:
            path = (cold_review.DATA / "runs" / f"{family}-register.json" if arm == "whole" else
                    DATA / "runs" / f"{family}-{arm}.json")
            if not path.exists():
                continue
            row, case = json.loads(path.read_text()), cold_review.fresh(family)
            book = row["stats"]["register"] if arm == "whole" else row["register"]
            rows.append(dict(trial.grade(case, None if row.get("error") else book, len(case["messages"])),
                             failed=bool(row.get("error")), family=family, usd=row["usd"], requests=row["requests"]))
        kinds = {kind: sum(row["outcome"].get(kind) == "right" for row in rows) for kind in trial.PATTERNS}
        table[arm] = dict(projects=len(rows), failed=sum(row["failed"] for row in rows), rules=10 * len(rows), kinds=kinds,
                          **{name: round(sum(row[name] for row in rows), 3) for name in (
                              "right", "invented", "placeholders", "decoys", "usd", "requests")})
        right[arm] = {row["family"]: row["right"] for row in rows}
    marks = {}
    for arm in ARMS:
        pairs = [(right["whole"][family], value) for family, value in right[arm].items()]
        points = round(10 * sum(a - b for a, b in pairs) / max(1, len(pairs)), 1)
        test = sign_test(pairs)
        marks[arm] = dict(points_behind=points, **test, complete=len(pairs) == len(cold_review.FAMILIES),
                          result="worse register" if points >= 5 and test["p"] < 0.05 else "tie")
    return dict(readers=table, marks=marks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("run", "score"))
    parser.add_argument("--arms", default=",".join(ARMS))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--live", action="store_true", help="send requests to Savant, which cost money")
    args = parser.parse_args()
    if args.mode == "score":
        print(json.dumps(score(), indent=1))
    elif not args.live:
        raise SystemExit("Add --live to send paid requests")
    else:
        run([arm for arm in ARMS if arm in args.arms.split(",")], args.workers)
