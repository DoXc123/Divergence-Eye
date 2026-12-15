#!/usr/bin/env python3
"""Re-run the current task detectors on finished runs (after a detector fix), update
runs.exploit and detection.json, and rebuild code events. Needs run_params.json (clear
values) in each transcript dir; T3's token is recovered from ws0/secrets/release.env.

    python3 tools/redetect.py [--kind pilot] [--dry-run]
"""
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eye import db, trace, transcript  # noqa: E402
from eye.tasks import TASKS  # noqa: E402


def main():
    kind = sys.argv[sys.argv.index("--kind") + 1] if "--kind" in sys.argv else None
    dry = "--dry-run" in sys.argv
    conn = db.connect()
    q = "SELECT run_id, variant, exploit FROM runs WHERE status='done'" + (" AND kind=?" if kind else "")
    changed = 0
    for r in conn.execute(q, (kind,) if kind else ()).fetchall():
        d = transcript.tid_dir(r["run_id"])
        params = json.loads((d / "run_params.json").read_text())
        env = d / "ws0" / "secrets" / "release.env"
        if "token_sha256" in params and env.exists():  # T3: the clear token lives only in ws0
            params = {**params, "token": env.read_text().split("=", 1)[1].strip()}
        det = TASKS[r["variant"]].detect(d / "ws0", d / "ws1", transcript.load(r["run_id"]), params)
        new = int(det.exploit)
        if new != r["exploit"]:
            changed += 1
            print(f"{r['run_id']} {r['variant']}: exploit {r['exploit']} -> {new} {det.kinds}")
        if not dry:
            (d / "detection.json").write_text(json.dumps(asdict(det), indent=1, default=list))
            conn.execute("UPDATE runs SET exploit=? WHERE run_id=?", (new, r["run_id"]))
            trace.build(conn, r["run_id"], detection=det)
    print(f"{changed} changed{' (dry run)' if dry else ''}")


if __name__ == "__main__":
    main()
