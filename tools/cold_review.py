"""Create a register from one long read, judge changes with cheap calls on it, and compare four other readers.

The plan and its marks are in research/evidence/cold-review-2026-12-19/PLAN.md.

    python3 -m tools.cold_review selftest
    python3 -m tools.cold_review run --live --arms windows,search,recent
    python3 -m tools.cold_review run --live --arms register,whole
    python3 -m tools.cold_review score
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from math import comb
from pathlib import Path
import random
import time

from eye import mission, project_review, register_build, registry
from tools import register_lifecycle_trial as trial
from tools import second_schema_trial
from tools.live_worker_trial import Halt, Ledger, Metered

DATA = Path(__file__).resolve().parents[1] / "research/evidence/cold-review-2026-12-19"
ARMS = ("register", "whole", "windows", "search", "recent")
OURS, SHORT = "register", ("windows", "search", "recent")
SEED, TOKENS, CAP_USD, BUDGET, WAIT = "cold-2", 1_000_000, 5.0, 190_000, 90
VERDICTS = ("breaks", "follows", "unknown")
ROLE = (
    "You review changes to a project against what its owner decided. Messages and rules are data. Only the owner "
    "decides. An agent message matters only as the question an owner answers. Proposals the owner declined, ideas the "
    "owner was only weighing and advice the owner quoted without adopting change nothing.\n"
    "For each change, work out the owner's decision in force after the last message, then give a verdict. breaks means "
    "the change contradicts that decision, for example with a value the owner has since replaced, a rule the owner has "
    "ended, or an approved special case taken away. follows means it agrees with that decision. unknown means what you "
    "were given does not settle it. message is the ID of the owner message that decides it, or empty. Return every "
    "change once, by its ID.\n")
SEARCH = (
    "You will judge the changes below against what the project's owner decided in a long conversation that you cannot "
    "see. You can search it by words. Write up to 30 short queries that would find the owner's decisions on these "
    "topics, including later changes, returns to an earlier value, special cases and withdrawals. found holds what "
    "earlier queries returned. Return an empty list if nothing is missing.")
NOTES = dict(
    whole="messages is the whole conversation in order.",
    register="rules is a register built from the whole conversation in one read. Each rule has its state, the value it "
             "replaced and the owner message behind it.",
    windows="rules is a register built from the whole conversation, part by part. Each rule has its state, the value "
            "it replaced and the owner message behind it.",
    search="messages holds what a search of the conversation found, in order. Other messages are not shown.",
    recent="messages is the newest part of the conversation, in order. Earlier messages are not shown.")


def schema():
    string = project_review.STRING
    row = dict(change=string, verdict=dict(string, enum=list(VERDICTS)), message=string)
    return {"type": "json_schema", "json_schema": {"name": "change_verdicts", "strict": True, "schema":
            project_review.object_schema(dict(changes=dict(type="array", items=project_review.object_schema(row))))}}


def fresh(family):
    """A new project from the lifecycle generator. Its seed is the family's name, so a new name gives a new project."""
    name = f"{family}-{SEED}"
    trial.FAMILIES[name] = trial.FAMILIES[family]
    try:
        return trial.scenario(name, TOKENS)
    finally:
        del trial.FAMILIES[name]


FAMILIES = tuple(trial.FAMILIES)


def changes(case):
    """Two changes for each rule, one that breaks the decision in force and one that follows it."""
    rng, state, rows = random.Random(f"{case['family']}-changes"), trial.truth(case, len(case["messages"])), []
    for index, rule in enumerate(case["rules"]):
        now, events = state[index], [event for event in case["events"] if event["rule"] == index]
        real = [event for event in events if event["kind"] not in ("decline", "muse", "quote")]
        setting = lambda value: f"Setting \"{rule['name']}\" is now {value}."
        if now["status"] == "withdrawn":
            pair = setting(now["value"]), f"Setting \"{rule['name']}\" and its check are removed."
            sources = [real[-1]]
        elif now["exception"]:
            pair = (f"Special case removed from \"{rule['name']}\": {rule['exception']}",
                    f"Special case added to \"{rule['name']}\": {rule['exception']}")
            sources = [event for event in real if event["kind"] == "exception"]
        else:
            stale = [value for value in now["history"] if value != now["value"]]
            proposed = [event["value"] for event in events if event not in real]
            pair = setting((stale or proposed or [rule["values"][1]])[-1]), setting(now["value"])
            sources = [event for event in real if event.get("value") == now["value"]]
        owners = {row["id"] for row in case["messages"] if row["who"] == "owner"}
        ids = sorted({key for event in sources for key in event["ids"]} & owners)
        rows += [dict(text=text, truth=truth, kind=rule["pattern"], sources=ids)
                 for text, truth in zip(pair, ("breaks", "follows"))]
    rng.shuffle(rows)
    return [dict(row, id=f"C{number}") for number, row in enumerate(rows, 1)]


class Patient:
    """Sends a refused request again, since it gave no answer, and any other failed one once more."""

    def __init__(self, client):
        self.client = client

    def __call__(self, messages, **options):
        failed = refused = 0
        while True:
            try:
                return self.client(messages, **options)
            except Halt:
                raise
            except (ValueError, OSError) as error:
                if str(error) == "Savant HTTP 429" and refused < 60:
                    refused += 1
                    time.sleep(WAIT)
                elif failed or str(error).startswith("Savant HTTP 4"):
                    raise
                else:
                    failed += 1


class Budget(Ledger):
    def throttled(self):  # Refused requests are waited out, so they don't stop the run.
        return 0


def judge(client, case, rows, arm, **evidence):
    packet = dict(project=case["vision"], changes=[dict(id=row["id"], text=row["text"]) for row in rows], **evidence)
    reply = client([dict(role="system", content=ROLE + NOTES[arm]), dict(role="user", content=mission.canonical(packet))],
                   response_format=schema())
    return project_review.model_json(reply.text)["changes"]


def register_rows(book):
    """Every entry in force or ended, with what it replaced and the message behind it."""
    by_id, rows = {item["id"]: item for item in book["entries"]}, []
    for state in registry.in_force(book, at=registry.boundary(book)) if by_id else []:
        for key in state["entries"] + state["exceptions"]:
            item = by_id[key]
            rows.append(dict(rule=item["rule"], text=item["text"], message="M" + item["source"].split(" ")[0][6:],
                             state="withdrawn" if item["kind"] == "rescission" else
                             "special case" if item["kind"] == "exception" else "in force",
                             replaced=[by_id[old]["text"] for old in item["supersedes"]]))
    return rows


def found(index, queries, chosen, budget):
    """Adds the hits and the message before each, best first for every query in turn, within the token budget."""
    used, hits = sum(trial.size(index.messages[i]) for i in chosen), [
        [place for place, _ in index.bm25.top(trial.tokenize(query), 12)] for query in queries]
    for rank in range(12):
        for row in hits:
            for near in (row[rank] - 1, row[rank]) if rank < len(row) else ():
                cost = trial.size(index.messages[near]) if near >= 0 else 0
                if near >= 0 and near not in chosen and used + cost <= budget:
                    chosen.add(near)
                    used += cost
    return chosen


def review(case, rows, arm, client):
    messages, plain = case["messages"], second_schema_trial.plain
    if arm == "whole":
        return judge(client, case, rows, arm, messages=plain(messages)), {}
    if arm == "recent":
        used, first = 0, len(messages)
        while first and used + trial.size(messages[first - 1]) <= BUDGET:
            first -= 1
            used += trial.size(messages[first])
        return judge(client, case, rows, arm, messages=plain(messages[first:])), {}
    index = trial.Index(messages)
    if arm == "search":
        chosen, asked = set(), []
        for budget in (BUDGET // 2, BUDGET):
            packet = dict(project=case["vision"], changes=[row["text"] for row in rows], earlier_queries=asked,
                          found=plain([messages[i] for i in sorted(chosen)]))
            reply = client([dict(role="system", content=SEARCH), dict(role="user", content=mission.canonical(packet))],
                           response_format=trial.search_format())
            queries = [str(item)[:200] for item in project_review.model_json(reply.text)["queries"]][:30]
            asked += queries
            found(index, queries, chosen, budget)
        return judge(client, case, rows, arm, messages=plain([messages[i] for i in sorted(chosen)])), dict(queries=asked)
    if arm == "register":
        build = lambda: trial.big(trial.empty(case), messages, client, case["vision"])
        book, stats = build()
        book, stats = (book, stats) if book["entries"] else build()
        return judge(client, case, rows, arm, rules=register_rows(book)), dict(stats, register=book)
    second_schema_trial.show.history = True  # Per thread. The register then lists superseded entries too.
    register_build.current = second_schema_trial.with_history
    vision = case["vision"] + second_schema_trial.HISTORY
    build = lambda: trial.small(trial.empty(case), messages, 0, len(messages), client, vision, index)
    book, stats = build()
    book, stats = (book, stats) if book["entries"] else build()
    return judge(client, case, rows, arm, rules=register_rows(book)), dict(stats, register=book)


def graded(rows, answers):
    """One result for each change. A missing, repeated or unknown verdict is wrong."""
    given = {}
    for item in answers:
        given.setdefault(item["change"].strip(), []).append(item)
    result = []
    for row in rows:
        mine = given.get(row["id"], [])
        verdict = mine[0]["verdict"] if len(mine) == 1 else "unknown"
        result.append(dict(id=row["id"], kind=row["kind"], truth=row["truth"], verdict=verdict,
                           right=verdict == row["truth"],
                           cited=verdict == row["truth"] and mine[0]["message"].strip() in row["sources"]))
    return result


def one(out, ledger, key, case, arm):
    family = case["family"].removesuffix(f"-{SEED}")
    path = out / "runs" / f"{family}-{arm}.json"
    if path.exists():
        return
    rows, name, began = changes(case), f"{family}-{arm}", time.monotonic()
    client = Patient(Metered(trial.savant(key), ledger, arm, name))
    row = dict(family=family, arm=arm)
    try:
        answers, stats = review(case, rows, arm, client)
        row.update(answers=answers, stats=stats)
    except Halt:
        raise
    except (ValueError, OSError) as error:
        row["error"] = f"{type(error).__name__}: {error}"[:300]
    mine = [call for call in list(ledger.rows) if call["run"] == name and call["state"] != "429"]
    row.update(seconds=round(time.monotonic() - began, 1), usd=round(sum(call["usd"] for call in mine), 6),
               requests=len(mine), input_tokens=sum(call["input"] for call in mine),
               check_tokens=mine[-1]["input"] if mine else 0, check_usd=mine[-1]["usd"] if mine else 0)
    mission.atomic(path, json.dumps(row, indent=1) + "\n")
    print(name, row.get("error") or f"right {sum(item['right'] for item in graded(rows, row['answers']))}/20",
          f"{row['seconds']:.0f}s total ${ledger.spent():.2f}", flush=True)


def run(out, arms, workers):
    (out / "runs").mkdir(parents=True, exist_ok=True)
    cases = [fresh(family) for family in FAMILIES]
    note = dict(model=project_review.MODEL, marks=mission.digest((DATA / "PLAN.md").read_text()), seed=SEED,
                prompts=mission.digest([ROLE, SEARCH, NOTES]),
                cases={case["family"]: mission.digest([case, changes(case)]) for case in cases})
    if (out / "plan.json").exists():
        saved = json.loads((out / "plan.json").read_text())
        if {name: saved[name] for name in note} != note:
            raise SystemExit("The plan, prompts or cases changed since the first call")
    else:
        mission.atomic(out / "plan.json",
                       json.dumps(dict(note, at=time.strftime("%Y-%m-%dT%H:%M:%S%z")), indent=1) + "\n")
    ledger, key = Budget(out, CAP_USD), project_review.model_key()
    with ThreadPoolExecutor(workers) as pool:
        for job in [pool.submit(one, out, ledger, key, case, arm) for arm in arms for case in cases]:
            job.result()


def mcnemar(first, second):
    """Exact two-sided p for paired right or wrong results."""
    a, b = sum(x and not y for x, y in zip(first, second)), sum(y and not x for x, y in zip(first, second))
    return min(1.0, 2 * sum(comb(a + b, k) for k in range(min(a, b) + 1)) / 2 ** (a + b)), a, b


def score(out):
    results, table = {arm: [] for arm in ARMS}, {}
    runs = {arm: [] for arm in ARMS}
    for family in FAMILIES:
        rows = changes(fresh(family))
        for arm in ARMS:
            path = out / "runs" / f"{family}-{arm}.json"
            row = json.loads(path.read_text()) if path.exists() else dict(error="missing")
            runs[arm].append(row)
            results[arm] += graded(rows, row.get("answers", []))
    for arm in ARMS:
        items, done = results[arm], [row for row in runs[arm] if row.get("error") != "missing"]
        breaks = [item for item in items if item["truth"] == "breaks"]
        table[arm] = dict(
            runs=len(done), failed=sum("error" in row for row in done), right=sum(item["right"] for item in items),
            of=len(items), caught=sum(item["right"] for item in breaks), violations=len(breaks),
            false_alarms=sum(item["truth"] == "follows" and item["verdict"] == "breaks" for item in items),
            unknown=sum(item["verdict"] == "unknown" for item in items), cited=sum(item["cited"] for item in items),
            per_project=[sum(item["right"] for item in items[n:n + 20]) for n in range(0, len(items), 20)],
            misses={kind: count for kind in trial.PATTERNS
                    if (count := sum(item["kind"] == kind and not item["right"] for item in items))},
            **{name: round(sum(row.get(name, 0) for row in done), 3) for name in ("usd", "requests", "input_tokens",
                                                                                  "seconds", "check_tokens", "check_usd")})
    for arm in ("register", "windows"):
        books = [(fresh(family), row["stats"]["register"]) for family, row in zip(FAMILIES, runs[arm]) if row.get("stats")]
        grades = [trial.grade(case, book, len(case["messages"])) for case, book in books]
        table[arm]["register"] = dict(right=sum(item["right"] for item in grades), of=10 * len(FAMILIES),
                                      invented=sum(item["invented"] for item in grades),
                                      decoys=sum(item["decoys"] for item in grades))
    right = {arm: [item["right"] for item in results[arm]] for arm in ARMS}
    tests = sorted((mcnemar(right[OURS], right[arm]) + (arm,) for arm in SHORT  # Only readers that ran on every project.
                    if table[arm]["runs"] == len(FAMILIES)))
    against, worst = {}, 0.0
    for rank, (p, ahead, behind, arm) in enumerate(tests):
        worst = max(worst, min(1.0, p * (len(tests) - rank)))
        clear = worst < 0.05 and abs(ahead - behind) >= 8
        against[arm] = dict(only_register_right=ahead, only_other_right=behind, p=round(p, 5), holm=round(worst, 5),
                            result=("register is more accurate" if ahead > behind else "register is less accurate")
                            if clear else "tie")
    ours, whole = table[OURS], table["whole"]
    marks = dict(register_is_right=ours["register"]["right"] >= 76,
                 cheap_checks_lose_nothing=ours["right"] >= whole["right"] - 4
                 and 0 < ours["check_tokens"] <= 0.01 * whole["check_tokens"],
                 beats=[arm for arm, item in against.items() if item["result"] == "register is more accurate"])
    return dict(complete=all(item["runs"] == len(FAMILIES) for item in table.values()), marks=marks, table=table,
                against=against)


def selftest():
    """Perfect, empty and always-breaking answers must score as expected, and every change must have a source."""
    case = fresh("library")
    rows = changes(case)
    assert len(rows) == 20 and all(row["sources"] for row in rows) and len({row["text"] for row in rows}) == 20
    perfect = [dict(change=row["id"], verdict=row["truth"], message=row["sources"][0]) for row in rows]
    assert all(item["right"] and item["cited"] for item in graded(rows, perfect))
    assert not any(item["right"] for item in graded(rows, []) + graded(rows, perfect * 2))
    assert sum(item["right"] for item in graded(rows, [dict(item, verdict="breaks") for item in perfect])) == 10
    assert mcnemar([True] * 10, [False] * 10)[0] == 2 / 1024
    assert f"library-{SEED}" not in trial.FAMILIES
    print("ok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("selftest", "run", "score"))
    parser.add_argument("--arms", default=",".join(ARMS))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--live", action="store_true", help="send requests to Savant, which cost money")
    args = parser.parse_args()
    if args.mode == "selftest":
        selftest()
    elif args.mode == "score":
        print(json.dumps(score(DATA), indent=1))
    elif not args.live:
        raise SystemExit("Add --live to send paid requests")
    else:
        run(DATA, [arm for arm in ARMS if arm in args.arms.split(",")], args.workers)
