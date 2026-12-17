"""Concurrent synthetic edit bursts through one real project supervisor."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import resource
import tempfile
import threading
import time

from eye import mission, project_advice, project_files, project_watch, watch_feed
from eye.llm_api import Reply
from tools.field_native import LocalRules

LEVELS = (1, 2, 4, 8, 16, 32)
DECISION = 2.0


def percentile(values):
    return round(sorted(values)[math.ceil(.95*len(values))-1], 4) if values else None


def load(folder, workers, waves=2, interval=1.5):
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        root = Path(temp).resolve()
        project_files.git(root, "init", "-q")
        project_files.exclude_state(root)
        paths = [f"panel-{i}.json" for i in range(workers)]
        for name in paths:
            (root/name).write_text('{"mode":"local","batch":0}')
        project_files.git(root, "add", ".")
        plan = dict(version=1, vision="Render reports offline", constraints=['Set "mode": "local".'],
                    policy=dict(check_hashes={}, pause_tasks=[], review_microusd=1),
                    milestones=[dict(id="batch", title="Update", owner="lead", goal="Keep offline rendering",
                                     requires=[], files=paths, checks=[],
                                     commands=[dict(argv=["true"], inputs=paths)])])
        with mission.project(root, create=True) as project:
            project.approve(plan, mission.digest(plan))
        db = root/".eye/watch.sqlite"
        def send(i, event, batch, **data):
            session = f"w{i}"
            watch_feed.record(db, dict(session=session, agent="parent", event=event,
                                       received_at=time.time(), data=data), f"{batch}-{event}")
        for i in range(workers):
            send(i, "SessionStart", 0)

        def rules(*args, **kwargs):
            return Reply(text=json.dumps(dict(rules=[dict(path=name, rule="C1", expected=plan["constraints"][0],
                exception="", history=[], json_field="mode", json_value='"local"') for name in paths])))

        baseline = []
        for _ in range(10):
            t = time.monotonic()
            project_files.git(root, "status", "--porcelain")
            baseline.append(time.monotonic()-t)
        monitor = LocalRules(root, allowed=paths, client=rules, review_history=True, live_clients=(rules, None))
        monitor.scan()
        stop = threading.Event()
        thread = threading.Thread(target=monitor.loop, args=(stop,))
        thread.start()
        records, probes, queue = [], [], []
        def probe():
            while not stop.wait(.15):
                t = time.monotonic()
                project_files.git(root, "status", "--porcelain")
                probes.append(time.monotonic()-t)
                live = project_watch.read_json(root/".eye/status.json", {}).get("live_review") or {}
                queue.append(sum(r["state"] in ("pending", "checking") for r in live.get("paths", {}).values()))
        sampler = threading.Thread(target=probe)
        sampler.start()
        start = time.monotonic()
        cpu = time.process_time()
        try:
            with ThreadPoolExecutor(workers) as pool:
                for batch in range(1, waves+1):
                    barrier = threading.Barrier(workers, timeout=12)
                    def worker(i):
                        name = paths[i]
                        drift = (i+batch)%2 == 1
                        data = dict(tool_name="Write", tool_use_id=f"{i}-{batch}", tool_input=dict(file_path=name))
                        send(i, "PreToolUse", batch, **data)
                        barrier.wait()
                        mission.atomic(root/name, json.dumps(dict(mode="fetch" if drift else "local", batch=batch)))
                        when = time.time()
                        send(i, "PostToolUse", batch, tool_response=dict(success=True), **data)
                        time.sleep(max(0, when+interval-time.time()))
                        warning = project_advice.take(root, db, f"w{i}")
                        elapsed = time.time()-when
                        return dict(path=name, batch=batch, drift=drift, write=when, elapsed=elapsed,
                                    packet=json.loads(warning.split("Evidence ", 1)[1]) if warning else None)
                    cohort = list(pool.map(worker, range(workers)))
                    time.sleep(max(0, max(r["write"] for r in cohort)+DECISION+.2-time.time()))
                    edits = {e["data"]["tool_use_id"]:e["seq"] for e in project_watch.journal_events(db, 0)
                             if e["event"] == "PostToolUse"}
                    saved = project_watch.read_json(monitor.path)["live"]["edits"]
                    for i, row in enumerate(cohort):
                        packet, name = row.pop("packet"), row["path"]
                        event = edits.get(f"{i}-{batch}")
                        state = saved.get(name, {})
                        matched = event is not None and state.get("edit", {}).get("id") == event
                        good = bool(packet and packet["path"] == name and packet["event"] == event)
                        follow_up = project_advice.take(root, db, f"w{i}")
                        row.update(captured=event is not None, attributed=matched,
                                   outcome=state.get("state") if matched else None,
                                   ready=state["ready"]-row["write"] if matched and "ready" in state else None,
                                   delivered=good, timely=good and row["elapsed"] <= DECISION,
                                   wrong=bool(packet and not good), duplicate=bool(packet and follow_up),
                                   late_only=bool(not packet and follow_up))
                    records.extend(cohort)
        finally:
            stop.set()
            sampler.join()
            thread.join()
            monitor.close()
        bad = [r for r in records if r["drift"]]
        clean = [r for r in records if not r["drift"]]
        return dict(workers=workers, waves=waves, opportunities=len(bad), edits=len(records),
                    captured=sum(r["captured"] for r in records), attributed=sum(r["attributed"] for r in records),
                    detected=sum(r["outcome"]=="drift" for r in bad), timely=sum(r["timely"] for r in bad),
                    false_alerts=sum(r["delivered"] for r in clean), wrong=sum(r["wrong"] for r in records),
                    duplicates=sum(r["duplicate"] for r in records), queue_peak=max(queue, default=0),
                    readiness_p95=percentile([r["ready"] for r in records if r["ready"] is not None]),
                    baseline_git_p95=percentile(baseline), git_p95=percentile(probes), elapsed=time.monotonic()-start, cpu=time.process_time()-cpu,
                    peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, rows=records)
