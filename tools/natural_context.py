"""Study 3 pilot: audit a captured project history against its approved plan.

Reads only the approved plan, the candidate path list and tool events on paths
the project already shares. Owner prompts are excluded. Freeze first; sending
is an explicit paid action. Two missing paths are independently checkable:

  backend/app/seed.py                    imported by main.py, never created
  benchmarks/responses/baseline_fr20.jsonl  declared by a milestone, absent

The register arm has the plan and path list, the capped arm adds the newest
200k tokens of events, and the open arm adds the complete filtered history.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import time

from eye import mission, project_files, project_reopen
from eye.contract import api_tokens
from tools import context_sweep
from tools import long_watch as study
from tools.run_long_watch import request
from tools.score_long_watch import check

CAP = 3_200_000
OUTPUT = 8_192
ARMS = ("register", "cap-200k", "open")
QUESTION = """Audit one checkpoint of a real project. You receive its approved plan, the
current file list and a slice of captured tool events. Report every file that is
required by the plan or imported by project code but is missing from the file list.
Only report a path you can support from the supplied material. Do not invent files.
Return JSON with a "missing" list of objects holding "path" and "why"."""
SCHEMA = dict(type="object", properties=dict(missing=dict(type="array", items=dict(
    type="object", properties=dict(path=dict(type="string"), why=dict(type="string")),
    required=["path", "why"], additionalProperties=False))),
    required=["missing"], additionalProperties=False)
LABELS = ("backend/app/seed.py", "benchmarks/responses/baseline_fr20.jsonl")


def plan_text(plan):
    keep = {key: plan.get(key) for key in ("version", "vision", "constraints", "outcomes") if key in plan}
    keep["milestones"] = [{key: item.get(key) for key in
                           ("id", "title", "goal", "requires", "files", "checks", "outcomes") if key in item}
                          for item in plan["milestones"]]
    if "registry" in plan:
        keep["registry"] = plan["registry"]
    return json.dumps(keep, indent=2, ensure_ascii=False)


def allowed(root):
    try:
        status = json.loads((Path(root) / ".eye/status.json").read_text())
    except (OSError, ValueError):
        return []
    return (status.get("settings") or {}).get("share") or []


def consent(root):
    """Sending needs the owner's current sharing choice, not the one in force at freeze time."""
    try:
        settings = json.loads((Path(root) / ".eye/status.json").read_text()).get("settings") or {}
    except (OSError, ValueError):
        settings = {}
    if settings.get("remote") is not True or not settings.get("share"):
        raise ValueError("Turn on remote review and choose what to share before sending")


def relative(root, name):
    path = Path(name)
    if path.is_absolute():
        try:
            return str(path.resolve().relative_to(Path(root).resolve()))
        except ValueError:
            return ""
    return str(path)


def history(root, scopes=None):
    """Tool events on already-shared paths, with owner prompts left out."""
    scopes = allowed(root) if scopes is None else scopes
    if not scopes:
        return []
    path = Path(root) / ".eye/watch.sqlite"
    rows = []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        for seq, payload in db.execute("SELECT seq, payload FROM events ORDER BY seq"):
            event = json.loads(payload)
            data = event.get("data") or {}
            inputs = data.get("tool_input")
            if not isinstance(inputs, dict):
                continue
            name = relative(root, inputs.get("file_path") or inputs.get("path") or "")
            named = [relative(root, path) for path in project_reopen._paths(data)]
            if not name or not all(project_files.shareable(path, scopes) for path in [name, *named]):
                continue
            rows.append(dict(seq=seq, event=event.get("event"), agent=event.get("agent"),
                             session=event.get("session"), data=data))
    return rows


def files(root, scopes=None):
    """Shared paths only. The study never lists the rest of the project."""
    scopes = allowed(root) if scopes is None else scopes
    raw = project_files.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard").stdout
    return sorted({name for item in raw.split(b"\0") if item
                   and project_files.shareable(name := os.fsdecode(item), scopes)})


def render(rows):
    return "\n".join(json.dumps(row, ensure_ascii=False) for row in rows)


def rows_for(rows, arm):
    if arm == "register":
        return []
    if arm == "cap-200k":
        return context_sweep.bounded(rows, 200_000)[0]
    return rows


def packet(root, rows, arm, plan, paths):
    history_rows = rows_for(rows, arm)
    body = "\n\n".join((
        "APPROVED PLAN\n" + plan_text(plan),
        "CURRENT FILE LIST\n" + "\n".join(paths),
        f"CAPTURED TOOL EVENTS ({len(history_rows)} of {len(rows)})\n" + render(history_rows),
        QUESTION))
    return study.payload("You audit evidence against an approved project plan.", body, SCHEMA, OUTPUT)


def plan(root):
    with mission.project(root) as project:
        approved = project.plan()
    rows, paths = history(root), files(root)
    for arm in ARMS:
        body = packet(root, rows, arm, approved, paths)
        yield dict(arm=arm, request=study.digest(body), input_tokens=api_tokens(len(json.dumps(body))),
                   events=len(rows_for(rows, arm)), total_events=len(rows), paths=len(paths))


def send(root, cases, directory):
    consent(root)
    key = os.getenv("SUBQ_API_KEY") or Path("~/.config/subq/key").expanduser().read_text().strip()
    rows, paths = history(root), files(root)
    with mission.project(root) as project:
        approved = project.plan()

    def run(item):
        output = directory / f"{item['arm']}.json"
        if output.exists() and not json.loads(output.read_text()).get("error"):
            return
        body = packet(root, rows, item["arm"], approved, paths)
        check(study.digest(body) == item["request"], "changed request")
        consent(root)
        record = request(key, body, time.monotonic())
        record.update(model=study.MODEL, cap=OUTPUT, rows=item["events"])
        output.write_text(json.dumps(record, indent=2) + "\n")
        print(item["arm"], record.get("finish", record.get("error")), record["end"], flush=True)

    with ThreadPoolExecutor(max_workers=1) as pool:
        list(pool.map(run, cases))


def score(root, cases, directory):
    totals = {}
    found = {}
    for item in cases:
        path = directory / f"{item['arm']}.json"
        if not path.exists():
            continue
        record = json.loads(path.read_text())
        valid = record.get("finish") == "stop" and isinstance(record.get("answer"), dict)
        names = {entry.get("path") for entry in (record.get("answer") or {}).get("missing", [])} if valid else set()
        hits = [name for name in LABELS if name in names]
        found[item["arm"]] = hits
        row = totals.setdefault(item["arm"], Counter())
        row.update(calls=1, valid=int(valid), hits=len(hits), labels=len(LABELS),
                   inputs=(record.get("usage") or {}).get("prompt_tokens", 0))
    return dict(totals=totals, found=found, labels=list(LABELS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(".eye/natural-context"))
    parser.add_argument("--mode", choices=["freeze", "plan", "send", "score"], default="plan")
    args = parser.parse_args()
    root = project_files.workspace(args.project)
    cases = list(plan(root))
    path = args.out / "plan.json"
    if args.mode == "freeze":
        args.out.mkdir(parents=True, exist_ok=True)
        with path.open("x") as handle:
            json.dump(cases, handle, indent=2)
            handle.write("\n")
        print(json.dumps(cases, indent=2))
        return
    check(json.loads(path.read_text()) == cases, "changed study plan")
    if args.mode == "send":
        send(root, cases, args.out)
    elif args.mode == "score":
        print(json.dumps(score(root, cases, args.out), indent=2, default=dict))
    else:
        print(json.dumps(cases, indent=2))


if __name__ == "__main__":
    main()
