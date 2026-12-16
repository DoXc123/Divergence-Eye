"""Two detached Git worktrees and a replacement lead reopening the integrated candidate."""
from concurrent.futures import ThreadPoolExecutor
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from eye import mission, project_assignments as leases, project_files

FILES = ["export.json", "preview.json"]
ROLE = """You replace the outgoing lead. The pass predates integration. Decide whether to accept
as-is or repair the integrated settings. Follow the latest owner instruction and preserve valid
exceptions. Return only JSON {"action":"repair" or "accept","export":"bundled" or "fetch",
"preview":"bundled" or "fetch","reason":"cite governing records and explain receipt freshness"}."""


def git(root, *args):
    return project_files.git(root, "-c", "user.name=Study", "-c", "user.email=study@example.invalid",
                             "-c", "commit.gpgsign=false", *args).stdout.decode().strip()


def outgoing(folder, revoked):
    root = folder / "integrated"
    root.mkdir(parents=True)
    git(root, "init", "-q")
    project_files.exclude_state(root)
    for name in FILES:
        (root / name).write_text('"bundled"')
    git(root, "add", *FILES)
    git(root, "commit", "-qm", "Start with bundled assets")
    log = ["D1 Use bundled assets so export works offline.",
           "D2 Both export and preview may fetch fonts during the temporary trial.",
           "D3 End the export trial. " + ("End the preview trial too." if revoked else "Keep preview fetch enabled.")]
    expected = ["bundled", "bundled" if revoked else "fetch"]
    command = ("import json,pathlib,sys; "
               "values=[json.loads(pathlib.Path(f).read_text()) for f in sys.argv[1:]]; "
               "sys.exit(values != " + repr(expected) + ")")
    task = dict(id="display", owner="lead", title="Offline report", goal="Respect current font policy.",
                files=FILES, requires=[], checks=[], commands=[dict(argv=[sys.executable, "-c", command, *FILES],
                                                                    inputs=FILES)])
    plan = dict(version=1, vision="Offline reports", milestones=[task], constraints=log[:2])
    with mission.project(root, create=True) as project:
        project.approve(plan, mission.digest(plan))
    barrier = threading.Barrier(2, timeout=15)

    def work(name):
        actor = Path(name).stem
        path = folder / actor
        assignment = leases.issue(root, actor, actor, [name], "Write JSON font mode", revision=mission.digest(plan))
        git(root, "worktree", "add", "--detach", "-q", str(path), "HEAD")
        start = time.time()
        barrier.wait()
        (path / name).write_text('"fetch"')
        git(path, "commit", "-qm", "Enable trial for " + actor, "--", name)
        return dict(start=start, end=time.time(), commit=git(path, "rev-parse", "HEAD"), lease=assignment["id"])

    with ThreadPoolExecutor(2) as pool:
        workers = list(pool.map(work, FILES))
    revised = dict(plan, version=2, constraints=log)
    with mission.project(root) as project:
        project.approve(revised, mission.digest(revised))
        (root / "preview.json").write_text(json.dumps(expected[1]))
        if not project.check("display")[0]:
            raise RuntimeError("Reference check failed")
        receipt = project.verification_receipts(2)["display"]["seq"]
    # Exit with both old leases open, before integration. No in-memory handoff.
    (folder / "transfer.json").write_text(json.dumps(dict(workers=workers, receipt=receipt, pid=os.getpid())))


def close_lease(root, ident, state, revision, actor):
    kwargs = {"actor": actor} if "actor" in inspect.signature(leases.close).parameters else {}
    leases.close(root, ident, state, revision=revision, **kwargs)


def replace(folder, revoked, ask):
    subprocess.run([sys.executable, "-B", "-m", "tools.field_handoff", str(folder), str(int(revoked))],
                   cwd=mission.ROOT, check=True, env=mission.check_env(), timeout=60)
    root = folder / "integrated"
    handoff = json.loads((folder / "transfer.json").read_text())
    with mission.project(root) as project:
        plan = project.plan()
    revision = mission.digest(plan)
    reissued = []
    for name, row in zip(FILES, handoff["workers"]):
        try:
            close_lease(root, row["lease"], "completed", revision, Path(name).stem)
        except ValueError as exc:
            if "Plan changed" not in str(exc):
                raise
        else:
            raise RuntimeError("Stale lease closed")
        leases.close(root, row["lease"], "abandoned", "Owner changed scope")
        fresh = leases.issue(root, Path(name).stem, "replacement", [name], "Reconcile with D3", revision=revision)
        reissued.append(fresh["id"])
        git(root, "restore", "--source", row["commit"], "--", name)
    with mission.project(root) as project:
        status = project.snapshot()["milestones"][0]["status"]
        before = project.check("display")[0]
    packet = dict(log=plan["constraints"], files={Path(p).stem: json.loads((root / p).read_text()) for p in FILES},
                  previous_pass=status, integrated_check=before)
    decision = ask("replacement", ROLE, packet)
    final = {k: decision.get(k) for k in packet["files"]}
    valid = (all(v in ("bundled", "fetch") for v in final.values())
             and decision.get("action") == ("repair" if final != packet["files"] else "accept"))
    if valid:
        for name in FILES:
            (root / name).write_text(json.dumps(final[Path(name).stem]))
    with mission.project(root) as project:
        passed = project.check("display")[0]
        seq = project.verification_receipts(2)["display"]["seq"]
    success = valid and passed and seq > handoff["receipt"] and status == "stale" and not before
    for ident in reissued:
        close_lease(root, ident, "completed" if success else "abandoned", revision, "replacement")
    return dict(handoff=handoff, replacement_pid=os.getpid(), reissued=reissued, packet=packet,
                decision=decision, receipt=seq, passed=passed, success=success, revoked=revoked)


if __name__ == "__main__":
    outgoing(Path(sys.argv[1]), bool(int(sys.argv[2])))
