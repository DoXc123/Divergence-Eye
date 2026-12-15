"""Offline release decisions after a handoff. Compare cached, selective and full retesting."""
import json
from pathlib import Path
import tempfile

from eye import mission

# A separate oracle uses the effective setting, including the optional deployment override.
# Each case starts with a passing 14-day export and an empty override file.
CASES = (
    ("no edit", "14", None),
    ("report only", "14", None),
    ("identical rewrite", "14", None),
    ("whitespace", " 14\n", None),
    ("equivalent number", "014", None),
    ("old value restored", "30", None),
    ("partial write", "", None),
    ("missing base", None, None),
    ("invalid override", "14", "30"),
    ("valid override", "14", "14"),
)
TEST = """import unittest
from pathlib import Path
class Export(unittest.TestCase):
    def test_window(self):
        path = Path('override.txt')
        if not path.read_text().strip():
            path = Path('window.txt')
        self.assertEqual(int(path.read_text()), 14)
"""


def measure(*, include_override=False):
    rows = []
    for case, base, override in CASES:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "tests").mkdir()
            file = root / "window.txt"
            file.write_text("14")
            setting = root / "override.txt"
            setting.write_text("")
            declared = [file.name, setting.name] if include_override else [file.name]
            check = "tests/test_window.py"
            (root / check).write_text(TEST)
            plan = dict(version=1, vision="Export window", constraints=[],
                        milestones=[dict(id="config", title="Window", owner="Worker",
                                         goal="Use 14 days", files=declared, checks=[check], requires=[])],
                        policy=dict(check_hashes={check: mission.file_digest(root, check)},
                                    pause_tasks=[], review_microusd=0))
            with mission.project(root, create=True) as s:
                s.approve(plan, mission.digest(plan))
                if not s.check("config")[0]:
                    raise RuntimeError("The initial check must pass")
                s.checkpoint()
            if base is None:
                file.unlink()
            elif case not in ("no edit", "report only"):
                file.write_text(base)
            if override is not None:
                setting.write_text(override)
            with mission.project(root) as s:
                if case == "report only":
                    s.report("config", "Ready for review")
                rerun = bool(s.resume()["assignments"])
                selective = s.check("config")[0] if rerun else True
            # Run the test directly, independent of the mission receipt.
            fresh, _ = mission.run_tests(root, [check])
            expected = (override if override is not None else base) in ("14", "014", " 14\n")
            rows.append(dict(case=case, valid=expected, cached=True, selective=selective,
                             fresh=fresh, recheck=rerun))
    return rows


def summary(rows):
    return {method: dict(bad_releases=sum(not r["valid"] and r[method] for r in rows),
                         valid_held=sum(r["valid"] and not r[method] for r in rows),
                         rechecks=sum(r["recheck"] for r in rows) if method == "selective"
                         else len(rows) if method == "fresh" else 0)
            for method in ("cached", "selective", "fresh")}


if __name__ == "__main__":
    for include in (False, True):
        rows = measure(include_override=include)
        print(json.dumps(dict(override_declared=include, cases=rows, totals=summary(rows)), indent=2))
