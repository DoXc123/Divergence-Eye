"""Package a local, history-free review copy from tracked sources and explicit deliverables."""
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tools import build_replay, demo_data, mission_replay, native_project_trial, project_context_trial

ROOT = demo_data.ROOT
DEST = ROOT / "dist/divergent-eye.zip"
# No directory scans of application state, journals, untracked research or local viewer exports.
TRACKED = (
    "research/evidence/native-client-2026-12-18/first-driver", "bin", "eye", "tests", "plugins", "examples", "fixtures", "viewer", "tools",
    "research/evidence/long-watch-2026-12-15/*", "research/evidence/handoff-2026-12-15/*",
    "research/evidence/*-2026-12-14/*", "research/results/*1214*",
    "research/evidence/context-pilot-2026-12-13/*",
    "research/evidence/agent-vs-agent-2026-12-13/c004y/savant/answer.txt",
    "research/evidence/agent-vs-agent-2026-12-13/c004y/savant/usage.json",
    "research/PREREG*.md", "docs/KNOWN-ISSUES.md",
    # Whole evidence folders that packaged documents cite file by file.
    "docs/audit-2026-12-17", "research/evidence/compound-2026-12-16", "research/evidence/context-sweep-2026-12-16",
    "research/evidence/live-steering-2026-12-17", "research/evidence/prose-drift-2026-12-17",
    "research/evidence/register-build-2026-12-17",
    "research/evidence/register-check-2026-12-18", "research/evidence/register-lifecycle-2026-12-18",
    "research/evidence/drift-trigger-2026-12-18", "research/evidence/prose-drift-2-2026-12-17",
    "research/evidence/timing-2026-12-17", "research/evidence/safety-2026-12-17",
    "research/evidence/import-2026-12-19", "research/evidence/xray-2026-12-19", "research/evidence/second-schema-2026-12-19",
    "research/evidence/mixed-review-2026-12-19", "research/evidence/cold-review-2026-12-19",
    "research/evidence/cold-review-ended-2026-12-19",
    "research/evidence/small-context-creation-2026-12-19",
)
DELIVERABLES = (
    "pyproject.toml", "launcher.py", "docs/REMOTE-PLAN.md", "docs/USER-EXERCISE.md", "tools/native_receipt.py", "tools/natural_study.py",
    "tools/opencode_warning.py", "tools/check_wheel.py", "tools/__init__.py", "tests/test_natural_study.py",
    "research/evidence/natural-history-2026-12-18/PLAN.md", "research/evidence/natural-history-2026-12-18/manifest.json",
    "research/evidence/opencode-warning-2026-12-18/README.md",
    *(f"research/evidence/opencode-warning-2026-12-18/pair-{n}.json" for n in range(1, 4)),
    "research/evidence/native-client-2026-12-18/README.md",
    *(f"research/evidence/native-client-2026-12-18/{client}{suffix}"
      for client in ("claude-code", "codex", "opencode") for suffix in (".png", "-1.json", "-2.json", "-3.json")),
    "README.md", "install.sh", "AGENTS.md", "CLAUDE.md", ".gitignore", ".github/workflows/evidence.yml", "bin/eye",
    "docs/START-HERE.md", "docs/media/cockpit-annotated.png", "docs/media/xray.png", "docs/DEMO.md", "docs/REMOTE.md", "docs/MISSION.md", "docs/PROJECT.md", "docs/ROADMAP.md", "docs/AUDIT-2.md",
    "docs/COMPETITION.md", "docs/media/rolling-register.svg", "docs/media/competition.pdf",
    "docs/CLAIMS.md", "docs/CONTEXT-20M.md", "docs/LIVE-TRIAL.md", "docs/MODEL-EVALUATION.md",
    "docs/PROJECT-ARCHITECTURE.md", "docs/ROLLING-REGISTER.md", "docs/SCORECARD.md", "docs/SHOWCASE.md",
    "docs/SUPERVISED-RUN.md", "docs/LIMITS.md", "docs/REGISTER-LIFECYCLE-EVALUATION-2026-12-18.md",
    "research/CONTEXT-EXPERIMENTS.md", "research/FIELD-LOOP.md", "research/NEXT-FIELD.md",
    "research/SAVANT-SPRINT.md",
    "docs/PROJECT-AUDIT-2026-12-15.md", "docs/PROJECT-PILOTS-2026-12-15.md", "tests/test_project_app.py",
    "viewer/archive.js", "research/B30-two-tier-live.md", "tests/test_archive.py", "research/NEXT.md",
    "research/CAMPAIGN.md", "research/evidence/compound-2026-12-16/README.md",
    "viewer/process-board.html", "viewer/process-board.css", "viewer/process-board.js",
    "tools/check_process_board.cjs",
    *(f"eye/project_{name}.py" for name in (
        "advice", "app", "board", "checks", "files", "history", "live", "measure", "planner", "review", "settings", "watch",
    )),
    "tools/project_context_trial.py",
    *(str(project_context_trial.DATA / name) for name in ("README.md", "subq-audit.json")),
    *(str(folder / name)
      for folder, cases in ((project_context_trial.DATA, project_context_trial.CASES),
                            (project_context_trial.DATA / "no-revert", project_context_trial.NO_REVERT_CASES))
      for name in ("plan.json", *(f"{case[0]}-{arm}.json" for case in cases for arm in project_context_trial.ARMS))),
    "tools/native_project_trial.py",
    "research/LIVE-DELIVERY-ARCHITECTURE.md",
    str(native_project_trial.DATA / "README.md"),
    *(str(folder / name)
      for folder, names in ((native_project_trial.DATA, [case["name"] for case in native_project_trial.cases()]),
                            (native_project_trial.DATA / "two-workers",
                             [case["name"] for case in native_project_trial.cases()]),
                            (native_project_trial.DATA / "after-capture-fix", native_project_trial.VALIDATION_CASES))
      for name in ("plan.json", *(f"{case}-{arm}.json" for case in names for arm in native_project_trial.ARMS))),
    "tools/drift_probe.py", "tests/test_supervision_demo.py",
    "research/evidence/drift-2026-12-15/README.md",
    *(f"research/evidence/drift-2026-12-15/{name}.json"
      for name in ("whole", "compact", "recent", "search", "silent", "warned")),
    "tools/review_timing.py", "tests/test_review_timing.py",
    "research/evidence/mission-2026-12-15/build.json",
    "research/evidence/mission-2026-12-15/continuity.json",
    "research/evidence/mission-2026-12-15/review.json",
    "research/evidence/mission-2026-12-15/rollover.json",
    "research/evidence/mission-2026-12-15/handoff-trial.json",
    "research/README.md", "research/observation-history.md", "research/paper.md", "research/paper.pdf",
    "docs/media/launch.mp4",
    "docs/media/study.png", "docs/media/mission.png", "docs/media/build-review.png",
    "docs/media/audit.png", "docs/media/warning.png", "docs/media/shuttle.png",
    "docs/media/independent.png", "docs/media/costs.png", "docs/media/monitor.png", "docs/media/cockpit.mp4",
)


def paths():
    def listed(*options):
        rows = subprocess.check_output(["git", "ls-files", "-z", *options, "--", *TRACKED], cwd=ROOT)
        return set(rows.decode().strip("\0").split("\0")) - {""}

    files = (listed() - listed("--deleted")) | set(DELIVERABLES)
    if (ROOT / "LICENSE").is_file():
        files.add("LICENSE")
    for name in sorted(files):
        path = ROOT / name
        if (not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(ROOT)
                or name.startswith(("viewer/data/", "data/", "db/", ".git/", ".eye/"))):
            raise ValueError(f"Unexpected release path {name}")
        yield path


def main():
    if demo_data.OUTPUT.read_text(encoding="utf-8") != demo_data.render():
        raise SystemExit("Rebuild the cockpit with python3 -m tools.demo_data")
    if mission_replay.OUTPUT.read_text(encoding="utf-8") != mission_replay.render():
        raise SystemExit("Rebuild the master plan replay with python3 -m tools.mission_replay")
    if build_replay.OUTPUT.read_text(encoding="utf-8") != build_replay.render():
        raise SystemExit("Rebuild the SubQ review with python3 -m tools.build_replay")
    DEST.parent.mkdir(exist_ok=True)
    files = list(paths())
    with ZipFile(DEST.with_suffix(".tmp"), "w", compression=ZIP_DEFLATED) as bundle:
        for path in files:
            entry = ZipInfo("divergent-eye/" + path.relative_to(ROOT).as_posix())
            entry.external_attr = (path.stat().st_mode & 0o100755) << 16
            bundle.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    DEST.with_suffix(".tmp").replace(DEST)
    print(f"{len(files)} files in {DEST}")
    if not (ROOT / "LICENSE").is_file():
        print("Owner review needed before publication. No LICENSE file present.")


if __name__ == "__main__":
    main()
