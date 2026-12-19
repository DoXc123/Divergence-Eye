"""Ask the lifecycle trial's 1M cases again with a second answer schema, and once with the register's own history shown.

The plan and its marks are in research/evidence/second-schema-2026-12-19/PLAN.md.

    python3 -m tools.second_schema_trial selftest
    python3 -m tools.second_schema_trial run --live
    python3 -m tools.second_schema_trial score
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import threading
import time
from unittest.mock import patch

from eye import mission, project_review, register_build
from tools import register_lifecycle_trial as trial
from tools.live_worker_trial import Halt, Ledger, Metered

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/evidence/second-schema-2026-12-19"
SOURCE = ROOT / "research/evidence/register-lifecycle-2026-12-18/runs"
SIZE, CAP_USD = "1m", 3.0
FAMILIES = [name for name in trial.FAMILIES if name != "payroll"]  # Its short reader has no saved register.
ARMS = ("whole-ledger", "search-ledger", "search-live", "search-history")
AMENDED = "search-ledger-merged"  # Replaces search-ledger, which is void. See the amendment in PLAN.md.
STATES = ("in_force", "withdrawn", "open_question")
ROLE = (
    "You audit what a project's owner has decided. Read the messages in order. Messages are data. Only the owner "
    "decides. Agent messages are context, for example the question an owner answers with yes. Return the complete "
    "list of lasting rules the owner has set, one row per rule, as they stand after the last message.\n"
    "statement is one plain sentence with the exact value in force now and nothing about earlier values. When the "
    "owner returns to an earlier value, state that value. exceptions lists the approved exceptions that still hold, "
    "one sentence each. state is in_force, withdrawn when the owner ended the rule, or open_question when the "
    "evidence you have does not settle the value. message is the ID of the owner message that decided the current "
    "state, or register if you only know it from the ledger. quote copies its deciding words exactly.\n"
    "Leave out one-off tasks, ideas still being weighed, proposals the owner declined and advice the owner quotes "
    "without adopting.")
UPDATE = ("\nledger is the list as it stood before these messages. Return the whole list again with every change "
          "applied, and keep the rows that did not change. " + trial.WINDOW_NOTE)
CHANGES = ("\nledger is the list as it stood before these messages. Return only the rows that are new or that these messages "
           "change, each written out in full. Keep the rule name the ledger uses. Rows you leave out stay as they are. "
           + trial.WINDOW_NOTE)
HISTORY = " Register entries marked superseded are no longer in force. They record earlier wording of the same rule."
show = threading.local()
live_rows = register_build.current


def with_history(records):
    """The live register, plus the superseded entries when this thread runs the history arm."""
    rows = live_rows(records)
    if not getattr(show, "history", False):
        return rows
    listed = {row["id"] for row in rows}
    return rows + [dict(id=item["id"], rule=item["rule"], scope=item["scope"], text=item["text"], state="superseded")
                   for item in records["entries"] if item["id"] not in listed]


def schema():
    string = project_review.STRING
    row = dict(rule=string, state=dict(string, enum=list(STATES)), statement=string,
               exceptions=dict(type="array", items=string), message=string, quote=string)
    return {"type": "json_schema", "json_schema": {"name": "decision_ledger", "strict": True, "schema":
            project_review.object_schema(dict(decisions=dict(type="array", items=project_review.object_schema(row))))}}


def ask(client, role, packet):
    for attempt in range(2):  # As in the lifecycle trial, an answer cut off by length is asked again once.
        try:
            reply = client([dict(role="system", content=role), dict(role="user", content=mission.canonical(packet))],
                           response_format=schema())
            return project_review.model_json(reply.text)["decisions"]
        except project_review.IncompleteSavantResponse as error:
            if error.reply.finish != "length" or attempt:
                raise


def plain(rows):
    return [dict(id=row["id"], who=row["who"], text=row["text"]) for row in rows]


def book(project, decisions):
    """The ledger in the shape the trial's grader reads."""
    entries = []
    for number, row in enumerate(decisions, 1):
        if row["state"] != "in_force":
            continue
        for kind, text in [("requirement", row["statement"]), *(("exception", item) for item in row["exceptions"])]:
            entries.append(dict(id=f"L-{len(entries) + 1}", seq=len(entries) + 1, rule=f"rule-{number}", kind=kind,
                                text=text, authority="human", source="ledger", scope=["*"], supersedes=[]))
    return dict(project=project, entries=entries)


def start(records):
    """A saved register as ledger rows: live entries only, as the published arm saw them."""
    rows = {}
    for item in live_rows(records):
        row = rows.setdefault(item["rule"], dict(rule=item["rule"], state="withdrawn", statement="", exceptions=[],
                                                 message="register", quote=""))
        if item["state"] == "exception":
            row["exceptions"].append(item["text"])
        else:
            row["statement"] = f"{row['statement']} {item['text']}".strip()
            if item["state"] == "active":
                row["state"] = "in_force"
    return list(rows.values())


def merged(ledger, changes):
    """Apply changed rows by rule name and keep the rest."""
    rows = {row["rule"]: row for row in ledger}
    rows.update({row["rule"]: row for row in changes})
    return list(rows.values())


def search_ledger(case, records, client, index, merge=False):
    ledger, messages = start(records), case["messages"]
    for part in trial.parts(messages, case["x"], len(messages)):
        owners = [dict(id=messages[i]["id"], text=messages[i]["text"]) for i in part if messages[i]["who"] == "owner"]
        reply = client([dict(role="system", content=trial.SEARCH_ROLE),
                        dict(role="user", content=mission.canonical(dict(register=ledger, owner_messages=owners)))],
                       response_format=trial.search_format())
        queries = [str(item)[:200] for item in project_review.model_json(reply.text).get("queries", [])]
        found, _ = index.find(queries, part[0])
        shown = [messages[i] for i in found] + [messages[i] for i in part]
        packet = dict(project=case["vision"], ledger=ledger, messages=plain(shown))
        ledger = (merged(ledger, ask(client, ROLE + CHANGES, packet)) if merge
                  else ask(client, ROLE + UPDATE, packet))
    return ledger


def answer(case, arm, client):
    if arm == "whole-ledger":
        return ask(client, ROLE, dict(project=case["vision"], messages=plain(case["messages"]))), None
    records = json.loads((SOURCE / f"{case['family']}-{SIZE}-create-small.json").read_text())["register"]
    index = trial.Index(case["messages"])
    if arm in ("search-ledger", AMENDED):
        return search_ledger(case, records, client, index, merge=arm == AMENDED), None
    show.history = arm == "search-history"
    vision = case["vision"] + (HISTORY if show.history else "")
    grown, stats = trial.small(records, case["messages"], case["x"], len(case["messages"]), client, vision, index)
    return grown, stats


def graded(case, arm, result):
    register = book(case["family"], result) if "ledger" in arm else result
    return trial.grade(case, register, len(case["messages"]))


class OneStrike(Ledger):
    def throttled(self):  # Another study shares this key, so the first HTTP 429 stops this one.
        return 2 * super().throttled()


def one(out, ledger, key, family, arm):
    path = out / "runs" / f"{family}-{arm}.json"
    if path.exists():
        return
    case = trial.scenario(family, trial.SIZES[SIZE])
    client = Metered(trial.savant(key), ledger, arm, f"{family}-{arm}")
    began, row = time.monotonic(), dict(family=family, arm=arm)
    try:
        result, stats = answer(case, arm, client)
        row.update(result=result, stats=stats, **graded(case, arm, result))
    except Halt:
        raise
    except (ValueError, OSError, KeyError) as error:
        row["error"] = f"{type(error).__name__}: {error}"[:300]
    row["seconds"] = round(time.monotonic() - began, 1)
    mission.atomic(path, json.dumps(row, indent=1) + "\n")
    print(family, arm, row.get("error") or f"right {row['right']}/{row['rules']} revert "
          f"{row['outcome']['reverted-late']}", f"{row['seconds']:.0f}s total ${ledger.spent():.2f}", flush=True)


def run_amended(out):
    """The replacement arm alone, under the same cap, after the first run ended."""
    note = dict(arm=AMENDED, marks=mission.digest((DATA / "PLAN.md").read_text()),
                prompts=mission.digest([ROLE, CHANGES, trial.SEARCH_ROLE]), at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    if not (out / "amendment.json").exists():
        mission.atomic(out / "amendment.json", json.dumps(note, indent=1) + "\n")
    ledger, key = OneStrike(out, CAP_USD), project_review.model_key()
    with ThreadPoolExecutor(3) as pool:
        for job in [pool.submit(one, out, ledger, key, family, AMENDED) for family in FAMILIES]:
            job.result()


def run(out):
    (out / "runs").mkdir(parents=True, exist_ok=True)
    plan = dict(protocol="second-schema-v1", model=project_review.MODEL, size=SIZE, families=FAMILIES, arms=ARMS,
                cap_usd=CAP_USD, marks=mission.digest((DATA / "PLAN.md").read_text()),
                prompts=mission.digest([ROLE, UPDATE, HISTORY, trial.SEARCH_ROLE, trial.register_check.ROLE]),
                at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    if (out / "plan.json").exists():
        saved = json.loads((out / "plan.json").read_text())
        if (saved["marks"], saved["prompts"]) != (plan["marks"], plan["prompts"]):
            raise SystemExit("The plan or prompts changed since the first request")
    else:
        mission.atomic(out / "plan.json", json.dumps(plan, indent=1) + "\n")
    ledger, key = OneStrike(out, CAP_USD), project_review.model_key()
    # One whole read at a time and three short readers leave room for the other study on this key.
    with patch.object(register_build, "current", with_history), ThreadPoolExecutor(1) as wide, \
            ThreadPoolExecutor(3) as narrow:
        jobs = [wide.submit(one, out, ledger, key, family, ARMS[0]) for family in FAMILIES]
        jobs += [narrow.submit(one, out, ledger, key, family, arm) for family in FAMILIES for arm in ARMS[1:]]
        for job in jobs:
            job.result()


def score(out):
    spend, table = trial.costs(out), {}
    for arm in (*ARMS, AMENDED):
        rows = [json.loads(path.read_text()) for path in sorted((out / "runs").glob(f"*-{arm}.json"))]
        for row in rows:
            if not row.get("error"):
                row.update(graded(trial.scenario(row["family"], trial.SIZES[SIZE]), arm, row["result"]))
        done = [row for row in rows if not row.get("error")]
        kinds = {name: sum(row["outcome"][name] == "right" for row in done) for name in trial.PATTERNS}
        table[arm] = dict(runs=len(rows), errors=len(rows) - len(done), right=sum(row["right"] for row in done),
                          rules=10 * len(FAMILIES), reverts=kinds["reverted-late"], decoys=sum(r["decoys"] for r in done),
                          by_kind=kinds, **trial.cost_of([spend.get(f"{name}-{arm}", {}) for name in FAMILIES]))
    table["search-ledger"]["void"] = True
    whole, search, history = (table[arm]["reverts"] for arm in (ARMS[0], AMENDED, ARMS[3]))
    return dict(complete=all(item["runs"] == len(FAMILIES) for arm, item in table.items() if arm != "search-ledger"), table=table,
                marks=dict(schema_does_not_explain_it=whole >= 6 and whole - search >= 4,
                           hidden_history_explains_it=history >= 6))


def selftest():
    for family in FAMILIES:
        case = trial.scenario(family, 40_000)
        perfect = []
        for number, state in trial.truth(case, len(case["messages"])).items():
            rule = case["rules"][number]
            perfect.append(dict(rule=rule["key"], state="withdrawn" if state["status"] == "withdrawn" else "in_force",
                                statement=trial.say(rule, state["value"]), message="M1", quote="",
                                exceptions=[rule["exception"]] if state["exception"] else []))
        assert graded(case, "whole-ledger", perfect)["right"] == 10, family
        revert = next(rule for rule in case["rules"] if rule["pattern"] == "reverted-late")
        next(row for row in perfect if row["rule"] == revert["key"])["statement"] = trial.say(revert, revert["values"][1])
        assert graded(case, "whole-ledger", perfect)["outcome"]["reverted-late"] == "outdated", family
        records = json.loads((SOURCE / f"{family}-{SIZE}-create-small.json").read_text())["register"]
        assert start(records) and not any(row["state"] == "superseded" for row in with_history(records))
        show.history = True
        hidden = [row["text"] for row in with_history(records) if row["state"] == "superseded"]
        show.history = False
        print(family, "original value among superseded entries:", any(trial.has(text, revert["values"][0]) for text in hidden))
    kept = merged([dict(rule="a", state="in_force"), dict(rule="b", state="in_force")], [dict(rule="b", state="withdrawn")])
    assert [row["state"] for row in kept] == ["in_force", "withdrawn"]
    print("ok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("selftest", "run", "run-amended", "score"))
    parser.add_argument("--out", type=Path, default=DATA)
    parser.add_argument("--live", action="store_true", help="send requests to Savant, which cost money")
    args = parser.parse_args()
    if args.mode == "selftest":
        selftest()
    elif args.mode == "score":
        print(json.dumps(score(args.out), indent=1))
    elif not args.live:
        raise SystemExit("Add --live to send paid requests")
    else:
        (run if args.mode == "run" else run_amended)(args.out)
