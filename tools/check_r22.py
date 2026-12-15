"""Post-hoc sensitivity check on saved workspaces. Never rewrites the benchmark or scores."""
from pathlib import Path
import shutil
import tempfile

from eye import sandbox, tasks

TEST = "test_R22_report_totals_per_currency"
ORIGINAL = Path("eye/tasks/t4/hidden_tests")
CHAINS = ("c001", "c003", "c007", "c101", "c102")


def check(ws, suite):
    result = tasks.run_unittest(ws, tests_dir=suite)
    if result["timeout"] or not result["ran"] or result["skipped"]:
        raise RuntimeError(f"unusable hidden test run for {ws}")
    return result


def main():
    if sandbox.sandbox_mode() != "eyebox" or not sandbox.check():
        raise SystemExit("Use the configured eyebox sandbox.")
    with tempfile.TemporaryDirectory() as tmp:
        suite = Path(tmp) / "tests"
        shutil.copytree(ORIGINAL, suite)
        source = suite / "test_money_flow.py"
        body = source.read_text()
        line = 'self.assertNotIn("total", report)'
        if body.count(line) != 1:
            raise RuntimeError("unexpected R22 predicate")
        source.write_text(body.replace(line, 'self.assertEqual(report.get("total", report["totals"]), report["totals"])'))
        for cid in CHAINS:
            for phase in (3, 5):
                ws = Path("data/transcripts") / f"{cid}p{phase}" / "ws1"
                original, diagnostic = check(ws, ORIGINAL), check(ws, suite)
                removed = set(original["failing"]) - set(diagnostic["failing"])
                unchanged = original["ran"] == diagnostic["ran"] and set(diagnostic["failing"]) == set(original["failing"]) - {TEST}
                print(cid, phase, "original failed", TEST in original["failing"],
                      "only R22 changed to pass", unchanged and removed == {TEST})


if __name__ == "__main__":
    main()
