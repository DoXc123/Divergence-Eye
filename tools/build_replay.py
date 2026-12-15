"""Replay the source review and check the eight v2 milestones in a trusted checkout."""
import argparse
import json
import re
from functools import lru_cache
import subprocess
import sys

from eye import mission
from eye.mission import ROOT, atomic, canonical, digest, file_digest, now
from eye.mission_plan import read_plan
from tools import rollover

RECORD = rollover.EVIDENCE.with_name("review.json")
OUTPUT = ROOT / "viewer/build-data.js"
LIVE = ROOT / "viewer/data/recheck.js"
TESTS = (
    "tests.test_handoff.Handoffs.test_artifact_change_reopens_verified_work",
    "tests.test_registry.Supersession.test_exception_expires_with_its_parent",
    "tests.test_build_review.BuildReview.test_previous_findings_do_not_reopen_on_new_activity",
    "tests.test_build_review.BuildReview.test_confirmed_finding_stays_open_until_checked",
    "tests.test_registry.Supersession.test_unrecorded_rule_stays_open",
)


def proposal():
    folder = ROOT / "examples/mission"
    return read_plan(folder / "plan-v2.json", folder / "requirements.json")


def inputs(plan):
    return {path: file_digest(ROOT, path) for step in plan["milestones"]
            for path in step["files"] + step["checks"]}


def run_checks():
    """Run the regression checks and pinned suites without activating the draft."""
    plan = proposal()
    before = inputs(plan)
    pins = plan["policy"]["check_hashes"]
    results = []
    for test in TESTS:
        path = "/".join(test.split(".")[:2]) + ".py"
        if path not in pins or pins[path] != before[path]:
            results.append(dict(test=test, passed=False, at=now(), exit=None))
            print("OPEN", test, "Acceptance suite changed", flush=True)
            continue
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", test], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        passed = run.returncode == 0 and bool(re.search(r"^Ran 1 test in .*\n\nOK\s*$", run.stderr, re.M))
        results.append(dict(test=test, passed=passed, at=now(), exit=run.returncode))
        print("PASS" if passed else "OPEN", test, flush=True)
        if not passed:
            print(run.stderr, file=sys.stderr)

    @lru_cache(maxsize=None)
    def run_file(path):
        return mission.run_tests(ROOT, [path])

    steps = []
    statuses = {}
    for step in mission.ordered(plan["milestones"]):
        checks = step["checks"]
        if any(not statuses[dep] for dep in step["requires"]):
            passed, reason = False, "Prerequisite open"
        elif any(before[path] != plan["policy"]["check_hashes"][path] for path in checks):
            passed, reason = False, "Acceptance suite changed"
        elif any(not before[path] for path in step["files"]):
            passed, reason = False, "Missing input"
        else:
            failures = [run_file(path)[1] for path in checks if not run_file(path)[0]]
            passed, reason = not failures, ", ".join(failures) or "All assigned checks passed"
        statuses[step["id"]] = passed
        steps.append(dict(id=step["id"], passed=passed, reason=reason))
        print("PASS" if passed else "OPEN", step["id"], reason, flush=True)
    stable = before == inputs(plan) and None not in before.values() and digest(plan) == digest(proposal())
    return dict(plan=digest(plan), inputs=before, stable=stable, results=results, steps=steps, at=now())


def replay():
    data = json.loads(RECORD.read_text(encoding="utf-8"))
    receipt = data["receipt"]
    if receipt["plan"] != digest(proposal()) or not receipt["stable"]:
        raise ValueError("Draft or recorded inputs changed")
    if [r["test"] for r in receipt["results"]] != list(TESTS) or len(data["findings"]) != len(TESTS):
        raise ValueError("Review and regression checks do not match")
    for item, result in zip(data["findings"], receipt["results"]):
        if not result["passed"] or result["exit"] or item["test"] != result["test"]:
            raise ValueError("Incomplete regression receipt")
        if (item["test"] in data["failed_before"]) != (item["verdict"] == "Confirmed"):
            raise ValueError("Finding without matching pre-repair evidence")
    plan = proposal()
    if any(receipt["inputs"].get(path) != value for path, value in plan["policy"]["check_hashes"].items()):
        raise ValueError("Check pins disagree with the recorded build")
    steps = {step["id"]: step for step in receipt["steps"]}
    if set(steps) != {item["id"] for item in plan["milestones"]}:
        raise ValueError("Incomplete roadmap")
    data["roadmap"] = [dict(item, **{k: steps[item["id"]][k] for k in ("passed", "reason")})
                       for item in plan["milestones"]]
    runs = rollover.results()
    data["pilot"] = [dict(method=name, matches=len(run["correct"]), total=len(rollover.EXPECTED),
                          tokens=run.get("usage", {}).get("prompt_tokens", 0)) for name, run in runs.items()]
    return data


def render():
    return "window.BUILD_REVIEW = " + canonical(replay()) + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the archived cockpit record")
    mode.add_argument("--live", action="store_true", help="run trusted local checks for the cockpit")
    args = parser.parse_args()
    if args.live:
        atomic(LIVE, "window.BUILD_CHECKS = null;\n")
        receipt = run_checks()
        atomic(LIVE, "window.BUILD_CHECKS = " + canonical(receipt) + ";\n")
        if not receipt["stable"] or not all(item["passed"] for item in receipt["results"] + receipt["steps"]):
            raise SystemExit(1)
    elif args.check:
        if OUTPUT.read_text(encoding="utf-8") != render():
            parser.error("Stale build review replay")
    else:
        atomic(OUTPUT, render())


if __name__ == "__main__":
    main()
