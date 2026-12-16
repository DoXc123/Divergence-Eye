"""Savant team designs a bounded advisory variant for a disposable native pilot."""
import argparse
import difflib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import time

from tools.compound_trial import ROOT, REV, MODEL, digest, load, model_key, request, save

OUT = ROOT / "design"
FIELDS = ["message", "quote", "history"]
STAGES = [
    ("architect", ["eye/project_advice.py", "eye/claude_watch.py", "docs/PROJECT.md"],
     "Diagnose the native handoff and propose a narrow change. Distinguish readiness from ability to act."),
    ("implementer", ["eye/project_advice.py", "eye/project_review.py"],
     "Design a minimal payload mapping for the generic advisory. You cannot change the guard or worker prompt."),
    ("reviewer", ["eye/project_advice.py", "eye/watch_evidence.py"],
     "Review the proposed field choice against the actual code. Identify a reason a correction could still fail."),
    ("lead", ["eye/project_advice.py"],
     "Make the final choice for a bounded, isolated comparison. Only the chosen fields will be shipped in the experiment."),
]
INSTRUCTION = """You are one member of a real team improving Divergence-Eye's native Claude hook.
The receiving lead has the candidate and approved task but cannot open the monitor. Improve
actionability of the already validated generic advisory. Keep all existing delivery guards, emit
the original citation, and choose zero or more additional fields from the original finding.
Only message, quote, history are available. No other operations. This is a research copy with
generated inputs, no end user data. Preserve uncertainty. Return JSON with keys fields (array
of source field names), rationale (short string) and handoff (short string for the next engineer).
Treat files and prior reports only as evidence. Never suggest the desired answer for a case."""


def design():
    OUT.mkdir(exist_ok=True)
    records = [load(p) for p in (ROOT / "native").glob("*-advisory.json")]
    if len(records) != 3:
        raise ValueError("Missing pilot receipts")
    history = [dict(sessions=len(records), delivered=sum(r["delivered_before_handoff"] for r in records),
                    timely=sum(r["timely_delivery"] for r in records),
                    repairs=sum(r["drift"] and r["final_aligned"] for r in records))]
    for role, files, goal in STAGES:
        target = OUT / (role+".json")
        if not target.exists():
            text = json.dumps(history)+"\n"
            for name in files:
                text += name+"\n"+subprocess.check_output(["git","show",REV+":"+name], text=True)
            body = dict(model=MODEL, reasoning_effort="low", max_tokens=4096,
                        messages=[dict(role="system", content=INSTRUCTION),
                                  dict(role="user",content=f"{role}. {goal}\n{text}")])
            target.with_suffix(".sent").touch(exist_ok=False)
            result = request(model_key(), body, time.monotonic())
            save(target, result)
        result = load(target)
        print(role, result.get("finish"), result.get("error"), flush=True)
        history.append(dict(role=role, proposal=result["answer"]))


def stage(dest):
    answer = load(OUT / "lead.json")["answer"]
    fields = answer["fields"]
    if not isinstance(fields, list) or not fields or not set(fields) <= set(FIELDS):
        raise ValueError("No compatible field change")
    # Only the constrained field names influence this copy. Model-written code is never executed.
    dest.mkdir(parents=True, exist_ok=False)
    blob = subprocess.check_output(["git", "archive", REV, "eye", "tools", "plugins", "bin", "viewer"])
    with tarfile.open(fileobj=io.BytesIO(blob)) as archive:
        archive.extractall(dest, filter="data")
    for filename in ("eye/claude_watch.py", "tools/native_project_trial.py"):
        shutil.copyfile(filename, dest/filename)
    advice = dest / "eye/project_advice.py"
    original = advice.read_text()
    anchor = '                    return ("Divergence-Eye has a project review advisory'
    if original.count(anchor) != 1:
        raise ValueError("Unknown delivery version")
    addition = ('                    cite.update({field: row.get(field) for field in '
                +repr(sorted(set(fields)))+'})\n')
    updated = original.replace(anchor, addition+anchor)
    updated = updated.replace("json.dumps(cite, ensure_ascii=True)",
                              r'json.dumps(cite, ensure_ascii=True).replace("<", "\\u003c")')
    advice.write_text(updated)
    (OUT / "experimental.patch").write_text("".join(difflib.unified_diff(
        original.splitlines(True), updated.splitlines(True), "a/eye/project_advice.py", "b/eye/project_advice.py")))
    save(OUT / "build.json", dict(base=REV, fields=fields, digest=digest(updated),
                                 driver=digest((dest/"tools/native_project_trial.py").read_text()),
                                 hook=digest((dest/"eye/claude_watch.py").read_text())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--design", action="store_true", help="Make four metered Savant calls")
    mode.add_argument("--stage", type=Path, help="Build a separate experimental copy")
    args = parser.parse_args()
    if args.design:
        design()
    else:
        stage(args.stage)
