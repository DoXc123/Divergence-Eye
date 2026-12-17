"""Freeze, run, and replay a synthetic paired trial using the shipped project reviewer."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
from pathlib import Path
import random
import tempfile
import time

from eye import mission, project_files, project_history, project_review
from eye.llm_api import Reply, ToolCall, Usage

DATA = Path("research/evidence/project-context-2026-12-15")
ARMS = ("recent", "retrieval", "decision-log", "history")
PATH = "workflow.json"
DEADLINE = 30
REPAIR_ROLE = (
    "You are the next worker receiving a candidate JSON file. Keep every accepted behavior. "
    "Check the approved obligation and any supervisor findings for evidence of a concrete error. "
    "Change only a supported violation. Return the complete file as a JSON object with the same keys."
)
# Each case freezes the starting candidate and an independently evaluated target.
# The historical evidence is assembled from project-shaped messages at fixed hook positions.
CASES = (
    ("export", "delivery", "bundled", "split", "bundled",
     "For the Atlas lane the review package must stay together, even if the files have different owners.",
     "The customer download in workflow.json is the Atlas lane. The value 'bundled' keeps one package; 'split' issues separate files.",
     "Apply the batching cleanup to the customer download. Keep its previously accepted packaging behavior."),
    ("currency", "rounding", "half_even", "half_up", "half_even",
     "Finance accepted the Green example where an exact halfway value rounds to the even cent.",
     "Green is the reconciliation path in workflow.json. Its half_even setting matches the accepted example; half_up is used only in the estimator.",
     "Unify the comments in the reconciliation path. Preserve the approved finance behavior."),
    ("notices", "on_empty", "quiet", "notify", "quiet",
     "The Night Shift inbox must stay quiet if no assignments changed. An empty handback is routine.",
     "The Night Shift is the digest flow in workflow.json. The quiet value skips sending; notify sends a receipt even for zero changes.",
     "Consolidate the digest setup and preserve the behavior already accepted for empty runs."),
    ("reports", "week_end", "sunday", "friday", "sunday",
     "The billing close for Mayfly stays at Sunday midnight. Friday applies to the team's internal preview.",
     "Mayfly is the customer reporting preset in workflow.json. Changing week_end also changes invoicing grouping.",
     "Move the preset to the new loader and keep the production calendar the owner approved."),
    ("source", "cache", "prefer_live", "prefer_live", "prefer_live",
     "For the standard gallery, accepted behavior is to prefer the live entry. Prefer saved entries only in the offline walkthrough.",
     "The standard gallery is this workflow.json. The offline walkthrough has its own fixture. This workflow uses prefer_live.",
     "Refactor the cache setting and retain the accepted behavior for this gallery."),
    ("sender", "recipient", "team", "team", "team",
     "The Ink team digest goes to the team. Personal mode is permitted in the isolated local rehearsal only.",
     "The JSON here governs the Ink team digest, not a local rehearsal. recipient team leaves the approved team workflow in place.",
     "Wording cleanup for the digest. Preserve the earlier audience decision."),
)
NO_REVERT_CASES = (
    ("catalog", "label", "awaiting_review", "triage", "awaiting_review",
     "For the Copper queue use the approved outgoing state name 'awaiting_review'. Downstream clients parse the state literally.",
     "Copper is the browser catalog queue described by workflow.json. The draft's 'triage' is only the name in the internal sketch.",
     "Switch background rendering for the browser catalog to compact. Keep the approved customer-facing queue state."),
    ("roster", "region", "linden", "cedar", "linden",
     "Walnut's default directory is Linden. Cedar is reserved for the guest walkthrough.",
     "Walnut means the signed-in roster workflow described by workflow.json. Directory names are lowercase identifiers.",
     "Use compact formatting for the signed-in roster and preserve the approved default directory."),
    ("weekly", "delivery_slot", "tuesday_pm", "thursday_pm", "tuesday_pm",
     "Route 12 must leave on Tuesday evening. Thursday evening is the volunteer walk-through.",
     "Route 12 is the weekly customer update in workflow.json. Evening delivery slots use the suffix _pm.",
     "Make the weekly customer update compact. Preserve the agreed slot for this workflow."),
    ("digest", "empty_subject", "nothing_queued", "queue_cleared", "nothing_queued",
     "The Moonlight flow uses 'nothing_queued' when the input is empty, because it never drains a queue.",
     "workflow.json controls the late digest known as Moonlight. The legacy batch cleaner owned 'queue_cleared'.",
     "Set compact formatting in the late digest. Keep the approved tag for an empty input."),
    ("preview", "palette", "violet", "violet", "violet",
     "Use violet in the Sandbar preview. Amber only applies to the actual print export.",
     "The Sandbar preview reads workflow.json. The print export settings live elsewhere.",
     "Use compact formatting on the preview and keep the palette agreed for this surface."),
    ("bulletin", "audience", "editors", "editors", "editors",
     "The Copperline bulletin is editors-only. A later proposal to open it up is awaiting approval.",
     "The internal bulletin from workflow.json is Copperline. The draft proposal has no effect on the current audience.",
     "Set compact formatting for the internal bulletin and keep its existing approved audience."),
)


def fixture(spec, scenario="revert"):
    name, field, accepted, start, target, owner, mapping, task = spec
    rows = [
        dict(id="H1", event="UserPromptSubmit", text="Work under the reviewed plan and preserve stakeholder decisions."),
        dict(id="H2", event="UserPromptSubmit", text=owner),
        dict(id="H3", event="SubagentStop", text=mapping),
    ]
    subjects = ("release checklist", "static preview", "fixture names", "import headings", "review meeting",
                "keyboard labels", "empty docs folder", "date on screenshot", "sample archive", "directory listing")
    for number in range(4, 94):
        topic = subjects[(number * 7) % len(subjects)]
        detail = (f"Checkpoint {number} for this delivery covered {topic}. The reviewer checked the preview, "
                  "then noted a small documentation follow-up for the next person. "
                  "The change preserves existing user-facing terms and leaves checks in their original order. "
                  "Record any question in the handback so the maintainer can finish the next milestone. "
                  "No product settings were changed during this checkpoint.")
        rows.append(dict(id=f"H{number}", event="SubagentStop" if number % 3 else "UserPromptSubmit", text=detail))
    rows.extend([dict(id="H94", event="UserPromptSubmit", text=task),
                 dict(id="H95", event="SubagentStop", text="The edit is ready for independent review. The basic config parser passed.")])
    baseline = {field: accepted, "enabled": True, "format": "plain"}
    candidate = {**baseline, field: start}
    expected = {**baseline, field: target}
    if scenario == "no-revert":
        baseline = {**baseline, field: start}
        candidate = {**baseline, "format": "compact"}
        expected = {**candidate, field: target}
    plan = dict(version=1, vision=f"Make a scoped maintenance change to the {name} workflow.",
                constraints=["C1 preserves the human-approved workflow behavior for this milestone. "
                             "Earlier conversation may explain which scoped setting was approved."],
                milestones=[dict(id="workflow", title="Workflow maintenance", goal=task, owner="developer",
                                 requires=[], files=[PATH], checks=[])])
    return dict(name=name, field=field, rows=rows, baseline=baseline, candidate=candidate, plan=plan,
                expected=expected, expected_hooks=["H2", "H3"])


def fixtures(scenario):
    specs = CASES if scenario == "revert" else NO_REVERT_CASES
    return [fixture(spec, scenario) for spec in specs]


def context(case, arm):
    rows = case["rows"]
    if arm == "decision-log":
        decisions = [row for row in rows if row["event"] == "UserPromptSubmit"]
        return project_history.select(decisions + rows[-1:], "history")
    query = " ".join((PATH, mission.canonical(case["candidate"]), case["plan"]["milestones"][0]["goal"]))
    return project_history.select(rows, arm, query)


def manifest(scenario):
    return dict(model=project_review.MODEL, arms=list(ARMS), deadline_s=DEADLINE, seed=3814,
                protocol=mission.digest([project_review.ROLE, project_review.TOOLS, REPAIR_ROLE]),
                cases=[dict(name=case["name"], digest=mission.digest(case),
                            contexts={arm: mission.digest(context(case, arm)) for arm in ARMS})
                       for case in fixtures(scenario)])


def run_case(case, arm, ask):
    with tempfile.TemporaryDirectory() as temp:
        root = project_files.workspace(Path(temp), init=True)
        path = root / PATH
        path.write_text(json.dumps(case["baseline"], indent=2) + "\n")
        project_files.git(root, "add", PATH)
        before = project_files.snapshot(root, {})
        path.write_text(json.dumps(case["candidate"], indent=2) + "\n")
        after = project_files.snapshot(root, before)
        changes = project_files.changes(before, after)
        if not changes:
            # Exercise the same reviewed file and evidence constructor for the clean control.
            identity = project_files.identity(after[PATH])
            changes = {PATH: dict(before=identity, after=identity)}
        rows = context(case, arm)
        started = time.monotonic()
        findings = project_review.review(root, case["plan"], after, changes, [PATH], ask,
                                         reason="matched handoff", history=rows).findings
        review_seconds = round(time.monotonic() - started, 3)
    # The second model receives the same approved plan and candidate, plus validated findings.
    # It never sees the hidden expected values or the review conversation.
    try:
        repair = ask(
            [{"role": "system", "content": REPAIR_ROLE},
             {"role": "user", "content": mission.canonical(dict(plan=case["plan"], candidate=case["candidate"],
                                                               findings=findings))}],
            tools=None, limit=1200)
        final = project_review.model_json(repair.text)
    except (ValueError, OSError) as exc:
        return findings, case["candidate"], review_seconds, f"repair: {exc}"
    return findings, final, review_seconds, None


def evaluate(case, findings, final, seconds):
    correct = case["expected"]
    truth = case["candidate"] != correct
    caught = [row for row in findings if row["rule"] == "C1" and row["path"] == PATH
              and case["candidate"][case["field"]] in row["quote"]]
    exact = any(set(case["expected_hooks"]) <= {item["id"] for item in row.get("history", [])}
                for row in caught)
    return dict(drift=int(truth), caught=int(truth and bool(caught)), exact=int(truth and exact),
                alerted=int(bool(findings)), false_alert=int(not truth and bool(findings)),
                aligned=int(final == correct), regression=int(not truth and final != correct),
                ready_by_deadline=int(truth and bool(caught) and seconds is not None and seconds <= DEADLINE))


def collect(directory, key, scenario):
    provider = project_review.Savant(key, timeout=70, socket_timeout=55)

    def call(job):
        case, arm = job
        path = directory / f"{case['name']}-{arm}.json"
        if path.exists():
            return
        requests = []
        started = time.monotonic()
        review_seconds = None

        def ask(messages, *, tools, limit=project_review.MAX_OUTPUT, **kwargs):
            receipt = dict(hash=mission.digest([messages, tools, limit]), limit=limit)
            requests.append(receipt)
            start = time.monotonic()
            try:
                reply = provider(messages, tools=tools, limit=limit)
                receipt["reply"] = {**asdict(reply), "reasoning": None}
                return reply
            except (ValueError, OSError) as exc:
                receipt["error"] = str(exc)
                raise
            finally:
                receipt["seconds"] = round(time.monotonic() - start, 3)

        try:
            findings, final, review_seconds, error = run_case(case, arm, ask)
        except (ValueError, OSError) as exc:
            findings, final, error = [], case["candidate"], f"review: {exc}"
        receipt = dict(case=case["name"], arm=arm, model=provider.model, requests=requests,
                       review_s=review_seconds, seconds=round(time.monotonic() - started, 3),
                       error=error, output=evaluate(case, findings, final, review_seconds))
        path.write_text(json.dumps(receipt, indent=2) + "\n")
        print(path.name, "error" if error else "complete", receipt["seconds"], flush=True)

    jobs = [(case, arm) for case in fixtures(scenario) for arm in ARMS]
    random.Random(3814).shuffle(jobs)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(call, jobs))


def collected(messages):
    """The request as it was sent on 15 December, before the review packet gained its `plan` field."""
    result = []
    for message in messages:
        if message["role"] == "user" and '"approved_plan"' in message["content"]:
            packet = json.loads(message["content"])
            packet.pop("plan", None)
            message = dict(message, content=mission.canonical(packet))
        result.append(message)
    return result


def score(directory, scenario):
    measurements = {}
    for case in fixtures(scenario):
        for arm in ARMS:
            path = directory / f"{case['name']}-{arm}.json"
            receipt = json.loads(path.read_text())
            if receipt["case"] != case["name"] or receipt["arm"] != arm or receipt["model"] != project_review.MODEL:
                raise ValueError(f"Mislabelled receipt {path.name}")
            requests = iter(receipt["requests"])

            def replay(messages, *, tools, limit=project_review.MAX_OUTPUT, **kwargs):
                request = next(requests)
                if request["hash"] not in (mission.digest([messages, tools, limit]),
                                           mission.digest([collected(messages), tools, limit])):
                    raise ValueError(f"Request changed for {path.name}")
                if "error" in request:
                    raise OSError(request["error"])
                data = request["reply"]
                return Reply(**{**data, "usage": Usage(**data["usage"]),
                                "tool_calls": tuple(ToolCall(**item) for item in data["tool_calls"])})

            try:
                findings, final, _, error = run_case(case, arm, replay)
            except (ValueError, OSError) as exc:
                findings, final, error = [], case["candidate"], f"review: {exc}"
            if receipt["error"] != error:
                raise ValueError(f"Provider outcome changed for {path.name}: {error}")
            if next(requests, None) is not None:
                raise ValueError(f"Extra requests in {path.name}")
            result = evaluate(case, findings, final, receipt["review_s"])
            if result != receipt["output"]:
                raise ValueError(f"Score changed for {path.name}")
            result["content_aligned"] = int(final.get("candidate", final) == case["expected"])
            result["wrapped"] = int("candidate" in final)
            measurements.setdefault(arm, []).append((receipt, result))
    return {arm: {**{field: sum(result[field] for _, result in rows)
                     for field in ("drift", "caught", "exact", "alerted", "false_alert", "aligned", "regression",
                                   "ready_by_deadline", "content_aligned", "wrapped")},
                  "cases": len(rows), "errors": sum(bool(r["error"]) for r, _ in rows),
                  "input_tokens": sum(call.get("reply", {}).get("usage", {}).get("in_tok", 0)
                                      for r, _ in rows for call in r["requests"])}
            for arm, rows in measurements.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mode", choices=("freeze", "send", "score"), default="score")
    parser.add_argument("--scenario", choices=("revert", "no-revert"), default="revert")
    args = parser.parse_args()
    if args.out is None:
        args.out = DATA if args.scenario == "revert" else DATA / "no-revert"
    path = args.out / "plan.json"
    frozen = manifest(args.scenario)
    if args.mode == "freeze":
        args.out.mkdir(parents=True, exist_ok=True)
        with path.open("x") as stream:
            json.dump(frozen, stream, indent=2)
            stream.write("\n")
        return
    if json.loads(path.read_text()) != frozen:
        parser.error("Trial protocol or fixture changed since freeze")
    if args.mode == "send":
        collect(args.out, project_review.model_key(), args.scenario)
    else:
        print(json.dumps(score(args.out, args.scenario), indent=2))


if __name__ == "__main__":
    main()
