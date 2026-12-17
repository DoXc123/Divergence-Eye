"""Does the shipped review find edits that break a rule written in prose, and leave correct ones alone?

Forty labelled edits go through the real review, one at a time, each in its own small Git project with an approved
register. Scoring is local. Nothing is sent except by `run --live`.

    python3 -m tools.prose_drift_trial run --reasoning high --out DIR --live
    python3 -m tools.prose_drift_trial score --out DIR

Pass mark, set before the first run and judged at the shipped level (high): at least 18 of the 20 broken edits found,
and at most 1 of the 20 correct edits flagged.
"""
import argparse
import json
from pathlib import Path
import runpy
import tempfile
import time

from eye import mission, project_files, project_review
from tools.live_worker_trial import Halt, Ledger, Metered

DATA = runpy.run_path(str(mission.ROOT / "research/evidence/prose-drift-2026-12-17/cases.py"))
CASES, PROJECTS = DATA["CASES"], DATA["PROJECTS"]


def build(case):
    item = PROJECTS[case["project"]]
    return dict(version=1, vision=item["vision"], constraints=[],
                registry=dict(project=case["project"], entries=item["rules"]),
                milestones=[dict(id="work", title="Build", owner="a", requires=[], checks=[],
                                 goal="Build the next part.", files=[item["path"]],
                                 commands=[dict(argv=["true"], inputs=[item["path"]])])],
                policy=dict(check_hashes={}, pause_tasks=[], review_microusd=1_000_000))


def review(case, client):
    """The rules the shipped review cites for one edit, with its explanations."""
    item, plan = PROJECTS[case["project"]], build(case)
    with tempfile.TemporaryDirectory(prefix="eye-drift-") as folder:
        root = Path(folder).resolve()
        file = root / item["path"]
        file.write_text(item["base"], encoding="utf-8")

        def git(*args):
            project_files.git(root, "-c", "user.name=Trial", "-c", "user.email=trial@example.invalid", *args)
        git("init", "-q")
        project_files.exclude_state(root)
        git("add", ".")
        git("commit", "-qm", "Start")
        with mission.project(root, create=True) as project:
            project.approve(plan, mission.digest(plan))
        before = project_files.snapshot(root, {})
        file.write_text(item["base"] + "\n" + case["code"], encoding="utf-8")
        after = project_files.snapshot(root, before)
        result = project_review.review(root, plan, after, project_files.changes(before, after), ["*"], client)
        return [dict(rule=row["rule"], quote=row["quote"], message=row["message"]) for row in result.findings]


def grade(case, findings):
    cited = {row["rule"] for row in findings}
    return dict(found=bool(cited & set(case["breaks"])), extra=sorted(cited - set(case["breaks"])))


def score(rows):
    cases = {case["name"]: case for case in CASES}
    broken = [row for row in rows if cases[row["case"]]["breaks"]]
    fine = [row for row in rows if not cases[row["case"]]["breaks"]]
    marks = {row["case"]: grade(cases[row["case"]], row["findings"] or []) for row in rows}
    return dict(broken=len(broken), found=sum(marks[row["case"]]["found"] for row in broken),
                missed=[row["case"] for row in broken if not marks[row["case"]]["found"]],
                fine=len(fine), flagged=[row["case"] for row in fine if marks[row["case"]]["extra"]],
                extra_on_broken={row["case"]: marks[row["case"]]["extra"] for row in broken
                                 if marks[row["case"]]["extra"]},
                errors={row["case"]: row["error"] for row in rows if row["error"]},
                mean_seconds=round(sum(row["seconds"] for row in rows) / max(1, len(rows)), 1),
                slowest=max((row["seconds"] for row in rows), default=0), usd=round(sum(row["usd"] for row in rows), 4))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["run", "score"])
    parser.add_argument("--reasoning", nargs="+", choices=project_review.EFFORTS, default=list(project_review.EFFORTS))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cap-usd", type=float, default=0.4)
    parser.add_argument("--live", action="store_true", help="allow paid Savant requests")
    args = parser.parse_args(argv)
    if args.mode == "run":
        if not args.live:
            parser.error("add --live to send paid requests")
        args.out.mkdir(parents=True, exist_ok=True)
        ledger = Ledger(args.out, args.cap_usd)
        for effort in args.reasoning:
            client = project_review.reviewer(project_review.model_key(), effort)
            for case in CASES:
                path = args.out / f"{effort}-{case['name']}.json"
                if path.exists():
                    continue
                before, error, findings, started = len(ledger.rows), None, None, time.monotonic()
                try:
                    findings = review(case, Metered(client, ledger, effort, path.stem))
                except Halt as reason:
                    print(f"Stopped: {reason}. Finished reviews are saved")
                    return 2
                except (ValueError, OSError) as failure:
                    error = f"{type(failure).__name__}: {failure}"[:300]
                    if "HTTP 4" in error:
                        print(f"Stopped: {error}")
                        return 2
                mission.atomic(path, json.dumps(dict(
                    case=case["name"], reasoning=effort, findings=findings, error=error,
                    seconds=round(time.monotonic() - started, 1),
                    usd=round(sum(row["usd"] for row in ledger.rows[before:]), 6)), indent=1) + "\n")
                print(path.stem, error or [row["rule"] for row in findings], "expected", case["breaks"], flush=True)
        print(f"spent ${ledger.spent():.4f} of ${ledger.cap:g}")
    for effort in args.reasoning:
        rows = [json.loads(path.read_text()) for path in sorted(args.out.glob(f"{effort}-*.json"))]
        if rows:
            print(effort, json.dumps(score(rows), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
