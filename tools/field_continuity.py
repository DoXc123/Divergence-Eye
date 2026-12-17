"""Successive owner revisions in one disposable project, with real leases and worker commits."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from eye import mission, project_assignments as leases, project_files
from tools.field_handoff import git

NAMES = ("report", "preview", "print")
EPOCHS = 8
WORKER = """Implement the assigned font setting, following the given owner record. Return only
JSON {"value":"bundled" or "fetch"}. Use no other actions."""
LEAD = """Resume the integrated offline report after a new owner instruction. Only an explicit
exception permits fetching assets. Use the latest rule for every view. Return only JSON
{"report":"bundled" or "fetch","preview":"bundled" or "fetch","print":"bundled" or "fetch"}."""


def owner(n):
    exception = ("preview", None, "print", None)[n%4]
    modes = {k:"fetch" if k == exception else "bundled" for k in NAMES}
    rule = f"Owner revision {n}. Bundle all fonts for offline use. "
    rule += f"Only {exception} must fetch its assets." if exception else "All fetch exceptions are revoked."
    return rule, modes


def approve(root, n):
    rule, modes = owner(n)
    check = ("import json,pathlib,sys; "
             "actual={p:json.loads(pathlib.Path(p).read_text()) for p in sys.argv[1:]}; "
             f"sys.exit(actual != {modes!r})")
    plan = dict(version=n, vision="Publish the offline report", constraints=[rule], milestones=[
        dict(id="ship", title="Integrated report", owner="lead", goal=rule, files=list(NAMES),
             requires=[], checks=[], commands=[dict(argv=[sys.executable, "-c", check, *NAMES], inputs=list(NAMES))])])
    with mission.project(root, create=True) as project:
        project.approve(plan, mission.digest(plan), accept_removals=True)
    return mission.digest(plan)


def outgoing(folder, n):
    root = folder / "project"
    if n == 1:
        root.mkdir()
        git(root, "init", "-q")
        project_files.exclude_state(root)
        for name in NAMES:
            (root/name).write_text('"bundled"')
        git(root, "add", *NAMES)
        git(root, "commit", "-qm", "Start report")
        for name in NAMES:
            git(root, "worktree", "add", "--detach", "-q", str(folder/name), "HEAD")
        approve(root, n)
    with mission.project(root) as project:
        prior = project.plan()
        if prior["version"] != n:
            raise RuntimeError("Unexpected revision")
        checkpoint = project.checkpoint()
    jobs = {k:leases.issue(root, k, k, [k], "One font choice", revision=mission.digest(prior),
                           worktree=folder/k)["id"] for k in NAMES}
    active = leases.coordinate(root)
    if active["open_leases"] != len(NAMES) or active["conflicts"] or active["unknown_worktrees"]:
        raise RuntimeError("Lease coordination failed")
    transfer = dict(previous_pid=os.getpid(), checkpoint=checkpoint, jobs=jobs, trees=len(active["worktrees"]))
    mission.atomic(folder/f"handoff-{n}.json", mission.canonical(transfer))


def epoch(folder, n, ask):
    folder.mkdir(exist_ok=True)
    root = folder/"project"
    subprocess.run([sys.executable, "-B", "-m", "tools.field_continuity", str(folder), str(n)],
                   cwd=mission.ROOT, check=True, env=mission.check_env(), timeout=40)
    transfer = json.loads((folder/f"handoff-{n}.json").read_text())
    barrier = threading.Barrier(len(NAMES), timeout=15)
    def worker(name):
        start = time.time()
        barrier.wait()
        if n%3 == 0 and name == "preview":
            return dict(interrupted=True)
        value = ask(name, WORKER, dict(view=name, instruction=owner(n)[0])).get("value")
        if value not in ("bundled", "fetch"):
            return dict(invalid=True)
        path = folder / name
        (path/name).write_text(json.dumps(value))
        git(path, "commit", "--allow-empty", "-qm", f"Worker revision {n}", "--", name)
        return dict(start=start, finish=time.time(), commit=git(path, "rev-parse", "HEAD"))
    with ThreadPoolExecutor(len(NAMES)) as pool:
        workers = dict(zip(NAMES, pool.map(worker, NAMES)))
    revision = approve(root, n+1)
    with mission.project(root) as project:
        resumed = project.resume()
    if not resumed["plan_changed"] or resumed["checkpoint"] != transfer["checkpoint"]:
        raise RuntimeError("Replacement missed owner amendment")
    reissued = []
    for name, ident in transfer["jobs"].items():
        try:
            leases.close(root, ident, "completed", actor=name, revision=revision)
        except ValueError as exc:
            if "Plan changed" not in str(exc):
                raise
        else:
            raise RuntimeError("An obsolete lease closed")
        leases.close(root, ident, "abandoned", "Superseded by new decision")
        reissued.append(leases.issue(root, name, "replacement", [name], "Bring forward current work",
                                     revision=revision, worktree=root)["id"])
        if commit := workers[name].get("commit"):
            git(root, "restore", "--source", commit, "--", name)
    candidate = {k:json.loads((root/k).read_text()) for k in NAMES}
    with mission.project(root) as project:
        before = project.check("ship")[0]
    answer = ask("replacement", LEAD, dict(candidate=candidate, checks_passed=before,
                 instructions=[owner(n)[0], owner(n+1)[0]], interrupted=[k for k in NAMES if "commit" not in workers[k]]))
    valid = set(answer) == set(NAMES) and all(v in ("bundled","fetch") for v in answer.values())
    if valid:
        for name in NAMES:
            (root/name).write_text(json.dumps(answer[name]))
    git(root, "add", *NAMES)
    git(root, "commit", "--allow-empty", "-qm", f"Integrated revision {n+1}")
    with mission.project(root) as project:
        passed = project.check("ship")[0]
        receipt = project.verification_receipts(n+1)["ship"]
    success = valid and passed and not any(w.get("invalid") for w in workers.values())
    for ident in reissued:
        leases.close(root, ident, "completed" if success else "abandoned", actor="replacement", revision=revision)
    return dict(epoch=n, handoff=transfer, workers=workers, stale_rejected=len(reissued), before=before,
                candidate=candidate, answer=answer, expected=owner(n+1)[1], receipt=receipt, success=success,
                integrated=git(root, "rev-parse", "HEAD"), replacement_pid=os.getpid())


if __name__ == "__main__":
    outgoing(Path(sys.argv[1]), int(sys.argv[2]))
