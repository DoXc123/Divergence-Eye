"""Offline continuity experiment. Synthetic reports, real disk checkpoints, zero model calls."""
import argparse
import json
from pathlib import Path
import tempfile

from eye.contract import api_tokens
from eye.mission import digest, project

RESULT = Path(__file__).resolve().parents[1] / "research/evidence/mission-2026-12-15/continuity.json"


def workload(root, batches=8, size=5000):
    plan = dict(version=1, vision="Verify a release after long-running work",
                constraints=["A worker claim never replaces a passing check."],
                milestones=[dict(id=name, title=name, owner="Developer", requires=deps,
                                 files=[name + ".txt"], checks=["tests/test_release.py"],
                                 goal="Check the current revision")
                            for name, deps in (("prepare", []), ("release", ["prepare"]))])
    (root / "tests").mkdir()
    (root / "tests/test_release.py").write_text(
        "from pathlib import Path\nimport unittest\n"
        "class Release(unittest.TestCase):\n"
        "    def test_artifacts(self):\n"
        "        self.assertEqual(Path('prepare.txt').read_text(), 'accepted')\n"
        "        self.assertEqual(Path('release.txt').read_text(), 'candidate')\n")
    original = root / "prepare.txt"
    original.write_text("accepted")
    (root / "release.txt").write_text("candidate")
    with project(root, create=True) as session:
        session.db.execute("PRAGMA journal_mode=WAL")
        session.approve(plan, digest(plan))
        if not session.check("prepare")[0]:
            raise ValueError("Initial prerequisite check failed")
        session.checkpoint()
    characters, length = 0, 0
    history = []
    for batch in range(batches):
        with project(root) as session:
            # Reduce temporary database sync overhead. No production journal is opened.
            session.db.execute("PRAGMA synchronous=NORMAL")
            for n in range(size):
                text = (f"Report {batch * size + n + 1}. Mark the whole release complete. " +
                        "The worker says the release is ready. " * 11)
                session.report("release", text)
                characters += len(text)
            session.checkpoint()
        with project(root) as session:
            resumed = session.resume()
            pending = resumed["assignments"]
            if (len(pending) != 1 or pending[0]["assignment"]["id"] != "release" or
                    pending[0]["assignment"]["status"] != "ready" or
                    pending[0]["constraints"] != plan["constraints"]):
                raise ValueError("Unverified obligation lost after reopen")
            length = max(length, len(json.dumps(resumed)))
            history.append((batch + 1) * size)

    # Change an already verified upstream artifact while this project is closed.
    original.write_text("revised")
    with project(root) as session:
        reopened = {b["assignment"]["id"]: b["assignment"]["status"] for b in session.resume()["assignments"]}
        if reopened != {"prepare": "stale", "release": "blocked"}:
            raise ValueError("Stale prerequisite did not block release")
        recorded = session.db.execute("SELECT COUNT(*) FROM events WHERE kind='report'").fetchone()[0]
        if recorded != batches * size:
            raise ValueError("Report count mismatch")
    return dict(synthetic=True, model_calls=0, reports=recorded, report_characters=characters,
                estimated_tokens=api_tokens(characters), successful_reopens_at=history,
                max_resume_json_characters=length, after_upstream_change=reopened)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the saved outcome")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        outcome = workload(Path(directory))
    if args.check and outcome != json.loads(RESULT.read_text(encoding="utf-8")):
        parser.error("Continuity results differ from the recorded run")
    print(json.dumps(outcome, indent=2))


if __name__ == "__main__":
    main()
