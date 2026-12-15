"""Package a local, history-free review copy from tracked sources and explicit deliverables."""
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tools import build_replay, demo_data, mission_replay

ROOT = demo_data.ROOT
DEST = ROOT / "dist/divergent-eye.zip"
# No directory scans of application state, journals, untracked research or local viewer exports.
TRACKED = (
    "eye", "tests", "plugins", "examples", "fixtures", "viewer", "tools",
    "research/evidence/long-watch-2026-12-15/*", "research/evidence/handoff-2026-12-15/*",
    "research/evidence/*-2026-12-14/*", "research/results/*1214*",
    "research/evidence/context-pilot-2026-12-13/*",
    "research/evidence/agent-vs-agent-2026-12-13/c004y/savant/answer.txt",
    "research/evidence/agent-vs-agent-2026-12-13/c004y/savant/usage.json",
    "research/PREREG*.md", "docs/KNOWN-ISSUES.md",
)
DELIVERABLES = (
    "README.md", ".gitignore", ".github/workflows/evidence.yml",
    "docs/DEMO.md", "docs/MISSION.md", "docs/AUDIT-2.md",
    "viewer/archive.js", "research/B30-two-tier-live.md", "tests/test_archive.py", "research/NEXT.md",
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
    "docs/media/study.png", "docs/media/mission.png", "docs/media/build-review.png",
    "docs/media/audit.png", "docs/media/warning.png", "docs/media/shuttle.png",
    "docs/media/independent.png", "docs/media/costs.png", "docs/media/monitor.png", "docs/media/cockpit.mp4",
)


def paths():
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", *TRACKED], cwd=ROOT)
    files = set(tracked.decode().strip("\0").split("\0")) | set(DELIVERABLES)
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
