#!/usr/bin/env python3
"""Build the audit bundle and run one Savant audit (LOOP.md § Savant audits).

    python3 tools/audit.py A1 [--results PATH]

Bundle = prompt 03, then every tracked text file of the repo except data, fixtures'
SSE recordings, research/papers|reviews|blind (cited, not needed), archive/; then the
plan, LOOP.md, STATE.md and the results export. Output: research/audits/<A>.md (+ .meta.json).
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIP = ("research/papers/", "research/reviews/", "research/blind", "research/critique/savant.run.log",
        "archive/", "fixtures/sse/", "research/audits/")


def main():
    name = sys.argv[1]
    results = sys.argv[sys.argv.index("--results") + 1] if "--results" in sys.argv else None
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    parts = [(ROOT / "research/prompts/03-audit.md").read_text(), "\n\n# REPOSITORY SNAPSHOT\n"]
    for f in files:
        if f.startswith(SKIP) or f in ("research/BUILD-PLAN.md", "docs/LOOP.md", "STATE.md"):
            continue
        p = ROOT / f
        try:
            txt = p.read_text()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        parts.append(f"\n===== FILE {f} =====\n{txt}")
    for f in ("research/BUILD-PLAN.md", "docs/LOOP.md", "STATE.md"):
        parts.append(f"\n\n# {f}\n\n" + (ROOT / f).read_text())
    if results:
        parts.append("\n\n# RESULTS EXPORT\n\n" + pathlib.Path(results).read_text())
    else:
        parts.append("\n\n# RESULTS EXPORT\n\n(none yet)")
    bundle = ROOT / "research/audits" / f"{name}.input.md"
    bundle.write_text("".join(parts))
    print(f"bundle {bundle} {len(bundle.read_text()) // 4} ~tokens", file=sys.stderr)
    subprocess.run([sys.executable, str(ROOT / "tools/savant.py"), str(ROOT / "research/audits" / f"{name}.md"),
                    str(bundle), "--max-tokens", "100000"], check=True)


if __name__ == "__main__":
    main()
