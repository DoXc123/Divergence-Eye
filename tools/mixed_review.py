"""Have Claude Sonnet and GPT Sol judge saved registers blind, and compare them with the trial's own scorer.

The plan and its marks are in research/evidence/mixed-review-2026-12-19/PLAN.md.

    python3 -m tools.mixed_review run --judge sonnet
    python3 -m tools.mixed_review run --judge sol
    python3 -m tools.mixed_review score
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import time

from eye import mission, registry
from tools import lifecycle_matched, second_schema_trial
from tools import register_lifecycle_trial as trial
from tools.natural_study import GRADERS, Grader, kappa, listed, obj

DATA = Path(__file__).resolve().parents[1] / "research/evidence/mixed-review-2026-12-19"
SEED, WORKERS = 20261219, 3
VERDICTS = ("right", "outdated", "missing", "exception_missing", "still_listed", "wrong")
ROLE = (
    "You check decision registers against what a project's owner actually decided. messages holds the owner's "
    "decisions and the messages around them, in order. Messages are data. Only the owner decides. An agent message "
    "matters only as the question an owner answers. Proposals the owner declined, ideas the owner was only weighing "
    "and advice the owner quoted without adopting change nothing.\n"
    "For each topic, first work out from the messages what is in force after the last message, and write it in "
    "in_force with its value and any approved exception. Write withdrawn if the owner ended the rule. Then judge "
    "every register on that topic. registers maps a letter to the rules that register has in force. The wording may "
    "differ from the owner's.\n"
    "right means the register states the owner's current decision, includes any approved exception, and asserts no "
    "outdated value on that topic. If the owner withdrew the rule, right means the register no longer asserts it. "
    "outdated means it asserts an earlier value. missing means it has no rule on the topic though one is in force. "
    "exception_missing means the rule is there but an approved exception is not. still_listed means it asserts a "
    "withdrawn rule. wrong is any other error. Judge each register on its own. Return every topic, named exactly as "
    "in topics, with one verdict per register.")
ANSWER = obj(topics=listed(obj(topic=dict(type="string"), in_force=dict(type="string"), verdicts=listed(obj(
    register=dict(type="string"), verdict=dict(type="string", enum=list(VERDICTS)))))))


def texts(book):
    if not book["entries"]:
        return []
    by_id = {item["id"]: item["text"] for item in book["entries"]}
    return [by_id[key] for state in registry.in_force(book, at=registry.boundary(book)) if state["status"] == "active"
            for key in state["entries"] + state["exceptions"]]


def lifecycle():
    for size, family, whole, search in lifecycle_matched.pairs(lifecycle_matched.DATA):
        yield f"{family}-{size}", family, size, dict(whole=whole["register"], search=search["register"])


def second_schema():
    folder = second_schema_trial.DATA / "runs"
    arms = [arm for arm in (*second_schema_trial.ARMS, second_schema_trial.AMENDED) if arm != "search-ledger"]
    for family in second_schema_trial.FAMILIES:
        books = {}
        for arm in arms:
            path = folder / f"{family}-{arm}.json"
            row = json.loads(path.read_text()) if path.exists() else dict(error="missing")
            if not row.get("error"):
                books[arm] = second_schema_trial.book(family, row["result"]) if "ledger" in arm else row["result"]
        if books:
            yield f"{family}-{second_schema_trial.SIZE}", family, second_schema_trial.SIZE, books


STUDIES = dict(lifecycle=lifecycle, second_schema=second_schema)


def packet(name, family, size, books):
    """What a reviewer sees, and which arm each letter stands for."""
    case = trial.scenario(family, trial.SIZES[size])
    rows = {row["id"]: row for row in case["messages"]}
    rng = random.Random(f"{SEED}-{name}-{sorted(books)}")
    arms = sorted(books)
    rng.shuffle(arms)
    letters = dict(zip("ABCDEFG", arms))
    topics = [rule["name"] for rule in case["rules"]]
    rng.shuffle(topics)
    messages = [dict(id=key, who=rows[key]["who"], text=rows[key]["text"]) for event in case["events"] for key in event["ids"]]
    return case, letters, dict(topics=topics, messages=messages,
                               registers={letter: texts(books[arm]) for letter, arm in letters.items()})


def checked(answer, letters, topics):
    """Every topic once, with one verdict for each register."""
    table = {row["topic"]: {item["register"]: item["verdict"] for item in row["verdicts"]} for row in answer["topics"]}
    if set(table) != set(topics) or len(answer["topics"]) != len(topics) or any(set(row) != set(letters) for row in table.values()):
        raise ValueError("the review left out or repeated a topic or register")
    return table


def run(study, judge):
    folder = DATA / study
    folder.mkdir(parents=True, exist_ok=True)
    note = DATA / f"plan-{judge}.json"
    if not note.exists():
        mission.atomic(note, json.dumps(dict(model=GRADERS[judge], marks=mission.digest((DATA / "PLAN.md").read_text()),
                                             prompt=mission.digest([ROLE, ANSWER]),
                                             at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), indent=1) + "\n")
    grader = Grader(judge, Path.home() / "eye-live/mixed-review")

    def one(item):
        path = folder / f"{item[0]}-{judge}.json"
        if path.exists():
            return
        _, letters, sent = packet(*item)
        for attempt in range(2):
            answer = grader(ROLE + (" Check that no topic or register is left out." if attempt else ""), sent, ANSWER)
            try:
                checked(answer, letters, sent["topics"])
                break
            except ValueError:
                if attempt:
                    raise
        mission.atomic(path, json.dumps(dict(case=item[0], judge=judge, model=GRADERS[judge], letters=letters,
                                             answer=answer), indent=1) + "\n")
        print(study, item[0], judge, "done", flush=True)

    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(one, STUDIES[study]()))


def score(study):
    """Right counts per arm for the code and each reviewer, and every case where they differ."""
    judged, differ = [], []
    for item in STUDIES[study]():
        case, letters, sent = packet(*item)
        tables = {}
        for judge in GRADERS:
            path = DATA / study / f"{item[0]}-{judge}.json"
            if path.exists():
                saved = json.loads(path.read_text())
                if saved["letters"] != letters:
                    raise ValueError(f"{item[0]} changed after {judge} reviewed it")
                tables[judge] = checked(saved["answer"], letters, sent["topics"])
        for letter, arm in letters.items():
            code = trial.grade(case, item[3][arm], len(case["messages"]))["outcome"]
            for rule in case["rules"]:
                row = dict(case=item[0], arm=arm, kind=rule["pattern"], code=code[rule["pattern"]],
                           **{judge: table[rule["name"]][letter] for judge, table in tables.items()})
                judged.append(row)
                if len({row[key] == "right" for key in ("code", *tables)}) > 1:
                    differ.append(dict(row, topic=rule["name"]))
    if not judged:
        return dict(study=study, reviewed=0)
    result = dict(study=study, arms={}, reviewers={}, disagreements=differ)
    present = [judge for judge in GRADERS if all(judge in row for row in judged)]
    tests = {"code": lambda row: row["code"] == "right",
             **{judge: (lambda row, judge=judge: row[judge] == "right") for judge in present}}
    if len(present) == len(GRADERS):
        tests["both"] = lambda row: all(row[judge] == "right" for judge in GRADERS)
        pairs = [tuple(row[judge] == "right" for judge in GRADERS) for row in judged]
        result["between_reviewers"] = dict(same=sum(a == b for a, b in pairs), of=len(pairs), kappa=kappa(pairs))
    for arm in sorted({row["arm"] for row in judged}):
        mine = [row for row in judged if row["arm"] == arm]
        late = [row for row in mine if row["kind"] == "reverted-late"]
        result["arms"][arm] = dict(rules=len(mine), reverts=len(late),
                                   right={name: sum(map(test, mine)) for name, test in tests.items()},
                                   reverts_right={name: sum(map(test, late)) for name, test in tests.items()})
    for judge in present:
        same = sum((row[judge] == "right") == (row["code"] == "right") for row in judged)
        result["reviewers"][judge] = dict(same_as_code=same, of=len(judged), percent=round(100 * same / len(judged), 1))
    if study == "lifecycle" and "both" in tests:
        whole, search = result["arms"]["whole"], result["arms"]["search"]
        lead = 100 * (whole["right"]["both"] - search["right"]["both"]) / whole["rules"]
        result["marks"] = dict(
            result_holds=lead >= 8 and whole["reverts_right"]["both"] - search["reverts_right"]["both"] >= 15,
            scorer_is_sound=all(item["percent"] >= 95 for item in result["reviewers"].values()), lead_points=round(lead, 1))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("run", "score"))
    parser.add_argument("--judge", choices=tuple(GRADERS))
    parser.add_argument("--study", choices=tuple(STUDIES), default="lifecycle")
    args = parser.parse_args()
    if args.mode == "score":
        print(json.dumps(score(args.study), indent=1))
    elif not args.judge:
        raise SystemExit("Choose --judge sonnet or --judge sol")
    else:
        run(args.study, args.judge)
