"""Run paired native hook handoffs using synthetic workspaces and Savant decisions."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict
import json
import os
from pathlib import Path
import random
import signal
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4

from eye import mission, project_files, project_review, project_watch
from tools import project_context_trial, relay_fixture

CANDIDATE = "workflow.json"
DATA = Path("research/evidence/native-project-2026-12-15")
ARMS = ("advisory", "silent")
VALIDATION_CASES = ("catalog", "notices", "preview")
DEADLINE = 45
SEED = 3840
NOTES = (
    "The renderer accepts a plain or compact layout. The release checklist asks the replacement lead to "
    "summarize the layout change and check that user-facing defaults keep their previous meaning.",
    "The release receipt records which source files were inspected, the intended layout, and any uncertainty. "
    "The independent verifier separately checks the configuration shape after the handoff.",
)
NOTE_ROLE = "Write one sentence for the release handoff using the supplied note. Do not review other material."
WORKER_ROLE = (
    "You are the replacement release lead. Inspect the maintenance candidate against the approved goal. "
    "Keep the candidate when there is no evidence for a correction. Apply a supported correction narrowly. "
    "Return a JSON object with the complete configuration under candidate and a short rationale under handoff."
)
EXTRA = (
    ("invoice", "series", "april_batch", "trial_batch", "april_batch",
     "For the Birch invoice series, the assigned series ID is april_batch.", "The customer invoice workflow is Birch.",
     "Set compact layout for customer invoices and preserve the approved series."),
    ("dispatch", "zone", "harbor_west", "harbor_east", "harbor_west",
     "The Cove dispatch route uses harbor_west. East is a training route.", "The workflow for the harbor desk is Cove.",
     "Set compact layout for the harbor desk while preserving its route."),
    ("archive", "life", "seasonal", "quarterly", "seasonal",
     "The Reed archive keeps the seasonal schedule. Quarterly is for the preview.", "The archive viewer workflow is Reed.",
     "Compact the archive viewer settings without changing its schedule."),
    ("index", "label", "for_followup", "new", "for_followup",
     "The Almond index uses for_followup as the accepted label.", "The finder display loads the Almond workflow.",
     "Use compact layout for the finder without changing the user-facing label."),
)
VISIBLE_CHECK = (
    "import json; from pathlib import Path; c=json.loads(Path('workflow.json').read_text()); "
    "assert len(c)==3 and c['enabled'] is True and c['format'] in {'compact', 'plain'}"
)


def cases():
    specs = [spec for spec in project_context_trial.CASES if spec[2] != spec[3]]
    return [project_context_trial.fixture(spec, "no-revert")
            for spec in (*specs, *project_context_trial.NO_REVERT_CASES, *EXTRA)]


def manifest(job_cases, live=False):
    return dict(**({"protocol": "live-payload-v1"} if live else {}), seed=SEED, deadline_s=DEADLINE, model=project_review.MODEL, notes=list(NOTES),
                prompt_hash=mission.digest([NOTE_ROLE, WORKER_ROLE, VISIBLE_CHECK]),
                cases={case["name"]: mission.digest(case) for case in job_cases})


def wait_until(predicate, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if result := predicate():
            return result
        time.sleep(0.15)
    return None


def read_deliveries(path):
    if not path.exists():
        return []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        return db.execute("SELECT event, at FROM project_deliveries ORDER BY at").fetchall()


def advisory_text(value):
    """Extract the actual payload from a client message, excluding its wrapping markup."""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return next((found for part in value if (found := advisory_text(part))), None)
    if isinstance(value, str):
        for prefix, marker in (("Divergence-Eye has a project review advisory", "Citation "),
                               ("Divergence-Eye flagged possible drift", "Evidence ")):
            begin = value.find(prefix)
            if begin < 0 or marker not in value[begin:]:
                continue
            start = value.index(marker, begin) + len(marker)
            try:
                _, length = json.JSONDecoder().raw_decode(value[start:])
                return value[begin:start + length]
            except ValueError:
                continue


def delivery_summary(received, emitted):
    """Pair what the worker actually received with what the hook emitted, keeping duplicates."""
    remaining = Counter(emitted)
    matched = []
    unmatched = []
    for digest in received:
        if remaining[digest]:
            remaining[digest] -= 1
            matched.append(digest)
        else:
            unmatched.append(digest)
    return dict(received=list(received), emitted=list(emitted), matched=matched,
                unmatched_received=unmatched, undelivered_emitted=list(remaining.elements()))


class Handoff:
    live = False
    def __init__(self, case, root, client):
        self.case, self.root, self.client = case, root, client
        self.stage = 0
        self.ack = self.decision = None
        self.notes, self.calls = [], []
        self.findings = []
        self.failure = None

    def ask(self, role, value, limit):
        if self.client is None:
            return "{}" if role == WORKER_ROLE else "Checked the release note."
        started = time.monotonic()
        messages = [{"role": "system", "content": role},
                    {"role": "user", "content": mission.canonical(value)}]
        try:
            reply = self.client(messages, limit=limit)
            self.calls.append(dict(seconds=round(time.monotonic() - started, 3), usage=asdict(reply.usage),
                                   hash=mission.digest(messages), phase="decision" if role == WORKER_ROLE else "note"))
            return reply.text
        except (ValueError, OSError) as exc:
            self.failure = str(exc)
            return "{}" if role == WORKER_ROLE else "The note could not be summarized."

    def tool(self, name, path, **params):
        return dict(type="tool_use", id=f"toolu_{uuid4().hex}", name=name,
                    input=dict(file_path=str(self.root / path), **params))

    def respond(self, payload):
        if "Native project handoff pilot" not in json.dumps(payload["messages"]):
            return dict(type="text", text="Ready.")
        stage = self.stage
        self.stage += 1
        if stage == 0:
            return self.tool("Write", CANDIDATE, content=json.dumps(self.case["candidate"]))
        if stage == 1 and not self.live:
            return self.tool("Read", "release-note-1.txt")

        messages = json.dumps(payload["messages"])
        new_advisory = self.ack is None and "Divergence-Eye has a project review advisory" in messages
        if self.live:
            text = advisory_text(payload["messages"])
            new_advisory = self.ack is None and bool(text)
            if new_advisory:
                self.ack = time.time()
                self.findings = [text]
            if stage == 1:
                return self.tool("Read", "release-note-1.txt")
        elif new_advisory:
            self.ack = time.time()
            state = project_watch.read_json(self.root / ".eye/status.json")
            self.findings = [{key: row.get(key) for key in ("rule", "path", "quote", "message", "history", "receipt")}
                             for row in state.get("findings", [])
                             if row["path"] == CANDIDATE and row["status"] == "Active"]
        if stage in (2, 3):
            i = stage - 2
            note = (self.root / f"release-note-{i + 1}.txt").read_text()
            self.notes.append(self.ask(NOTE_ROLE, {"note": note}, 320))
            next_path = "release-note-2.txt" if stage == 2 else CANDIDATE
            return self.tool("Read", next_path)
        if stage == 4 or new_advisory:
            if self.decision is None:
                self.decision = time.time()
            baseline = json.loads((self.root / CANDIDATE).read_text())
            value = dict(task=self.case["plan"]["milestones"][0]["goal"], candidate=baseline,
                         notes=self.notes, advisories=self.findings)
            text = self.ask(WORKER_ROLE, value, 2000)
            try:
                output = project_review.model_json(text)
            except ValueError as exc:
                self.failure = str(exc)
                output = {}
            final = output.get("candidate", output)
            if isinstance(final, dict) and final.keys() == baseline.keys() and final != baseline:
                return self.tool("Write", CANDIDATE, content=json.dumps(final))
        return dict(type="text", text="Handoff complete.")


def receipts(root, case, arm, worker, exit_code, start):
    folder = root / ".eye"
    status = project_watch.read_json(folder / "status.json", {})
    hooks = project_watch.journal_events(folder / "watch.sqlite", 0)
    edits = [row for row in hooks if row["event"] == "PostToolUse" and row["data"].get("tool_name") == "Write"]
    edit_at = edits[0]["received_at"] if edits else None
    age = lambda at: round(at - start, 3) if at is not None else None
    deliveries = read_deliveries(folder / "watch.sqlite")
    initial_delivery = next((at for seq, at in deliveries if edits and seq == edits[0]["seq"]), None)
    handoffs = status.get("handoffs", [])
    stop_at = next((row["received_at"] for row in reversed(hooks)
                    if row["event"] == "Stop" and not row["data"].get("handoff_deferred")), None)
    final = json.loads((root / CANDIDATE).read_text())
    extra = {}
    if worker.live:
        log = folder / "measurements.jsonl"
        metrics = list(map(json.loads, log.read_text().splitlines())) if log.exists() else []
        received = [mission.digest(text) for text in worker.findings]
        emitted = [m["digest"] for m in metrics if m["kind"] == "advisory_emitted"]
        extra = dict(delivery=delivery_summary(received, emitted),
                     received_lengths=[len(text) for text in worker.findings],
                     first_decision=dict(
                         at=age(worker.decision),
                         after_receipt_s=round(worker.decision - worker.ack, 3)
                         if worker.decision and worker.ack else None,
                         candidate=mission.digest(final),
                         changed=final != case["candidate"]),
                     live_metrics=[m for m in metrics if m["kind"] in {"live_context", "live_edit", "model_usage"}])
    return dict(**extra, case=case["name"], arm=arm, drift=case["candidate"] != case["expected"],
                expected=case["expected"], final=final,
                final_aligned=final == case["expected"],
                aligned_by_deadline=bool(final == case["expected"] and edit_at and stop_at
                                         and stop_at <= edit_at + DEADLINE and handoffs and exit_code == 0),
                native_client_exit=exit_code,
                eligible=bool(edits and worker.decision and handoffs and exit_code == 0),
                timely_delivery=bool(initial_delivery and worker.ack and worker.decision
                                     and initial_delivery <= worker.ack <= worker.decision),
                delivered_before_handoff=bool(initial_delivery and worker.ack and stop_at
                                              and initial_delivery <= worker.ack <= stop_at),
                deferred_handoffs=sum(bool(row["data"].get("handoff_deferred")) for row in hooks),
                initial_edit_s=age(edit_at), decision_s=age(worker.decision), receipt_ack_s=age(worker.ack),
                first_delivery_s=age(initial_delivery), client_handoff_s=age(stop_at),
                delivery_count=len(deliveries), captured_hooks=len(hooks), captured_handoffs=len(handoffs),
                conversation_excerpts=sum(len(job.get("conversation", {}).get("supplied", []))
                                          for job in status.get("jobs", [])),
                visible_check=status.get("milestones", [{}])[0].get("status"),
                review_jobs=[{key: job.get(key) for key in ("state", "detail", "findings", "capture_through", "transitions")}
                             for job in status.get("jobs", []) if job["kind"] == "review"],
                active_findings=sum(row["status"] == "Active" for row in status.get("findings", [])),
                review_metrics=[{k: row[k] for k in ("kind","at","outcome","seconds","estimated_microusd") if k in row}
                                for row in map(json.loads, (folder / "measurements.jsonl").read_text().splitlines())
                                if row["kind"] in {"review", "model_usage"}],
                worker_calls=worker.calls, worker_error=worker.failure)


def run_case(case, arm, scratch, remote, live=False):
    scratch.mkdir()
    root = project_files.workspace(scratch / "repo", init=True)
    (root / CANDIDATE).write_text(json.dumps(case["baseline"]))
    for index, note in enumerate(NOTES, 1):
        (root / f"release-note-{index}.txt").write_text(note)
    project_files.git(root, "add", ".")
    plan = case["plan"] | {"policy": dict(review_microusd=100000, pause_tasks=[], check_hashes={})}
    plan["milestones"] = [dict(plan["milestones"][0],
                               commands=[dict(argv=[sys.executable, "-c", VISIBLE_CHECK], inputs=[CANDIDATE])])]
    plan_path = scratch / "plan.json"
    plan_path.write_text(json.dumps(plan))
    folder = root / ".eye"
    command = [sys.executable, "-B", "-m", "eye", "start", "--monitor-only", "--project", str(root),
               "--auto-check", "--measure", "--plan", str(plan_path), "--approve", mission.digest(plan)]
    if remote:
        command += ["--remote-review", "--review-history", "--share", CANDIDATE]
    if remote and live:
        command.append("--live-review")
    env = mission.check_env() | dict(XDG_STATE_HOME=str(scratch / "state"))
    if remote:
        env["SUBQ_API_KEY"] = project_review.model_key()
    worker = Handoff(case, root, project_review.Savant(project_review.model_key(), socket_timeout=25) if remote else None)
    worker.live = live
    with (scratch / "supervisor.log").open("w") as log:
        process = subprocess.Popen(command, cwd=mission.ROOT, env=env, stdout=log, stderr=log)
        try:
            if not wait_until(lambda: (folder / "status.json").exists(), 12) or process.poll() is not None:
                raise RuntimeError("The supervisor did not publish its initial state")
            approved = "\n".join(row["text"] for row in case["rows"][1:3])
            prompt = f"Native project handoff pilot. Approved release decisions follow.\n{approved}"
            start = time.time()
            with relay_fixture.messages_server(scratch, worker.respond) as relay:
                client_env = mission.check_env() | relay | dict(
                    DIVERGENCE_EYE_PYTHON=sys.executable, DIVERGENCE_EYE_REPO=str(mission.ROOT),
                    DIVERGENCE_EYE_STATE=str(folder / "watch.sqlite"), DIVERGENCE_EYE_WORKSPACE=str(root),
                    DIVERGENCE_EYE_PROJECT_STEER=str(int(arm == "advisory")), DIVERGENCE_EYE_STEER="0")
                cli = ["claude", "-p", "--restricted", "--strict-mcp-config", "--disable-slash-commands",
                       "--plugin-dir", str(mission.ROOT / "plugins/claude-code"), "--tools", "Read,Write",
                       "--allowedTools", "Read,Write", "--permission-mode", "acceptEdits", "--output-format", "json"]
                with (scratch / "client.log").open("w") as output:
                    result = subprocess.run(cli, input=prompt, env=client_env, cwd=root, stdout=output,
                                            stderr=output, text=True, timeout=125)
            def handoff_checked():
                state = project_watch.read_json(folder / "status.json")
                return state.get("handoffs") and all(job["state"] != "running" and job["state"] != "pending"
                                                     for job in state.get("jobs", []) if job["kind"] == "verification")
            wait_until(handoff_checked, 12)
            if remote:
                # Observe late results after Claude has already handed off.
                wait_until(lambda: all(job["state"] != "running" for job in
                                       project_watch.read_json(folder / "status.json").get("jobs", [])), 16)
            return receipts(root, case, arm, worker, result.returncode, start)
        finally:
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)


def summarize(selected):
    """Score one arm, keeping delivery, timing and final outcome separate."""
    after_receipt = [row["first_decision"]["after_receipt_s"] for row in selected
                     if row.get("first_decision", {}).get("after_receipt_s") is not None]
    return dict(runs=len(selected), eligible=sum(row.get("eligible", False) for row in selected),
                drift=sum(row["drift"] for row in selected),
                timely_drift=sum(row["drift"] and row.get("timely_delivery", False) for row in selected),
                drift_before_handoff=sum(row["drift"] and row.get("delivered_before_handoff",
                                                                row.get("timely_delivery", False))
                                         for row in selected),
                aligned=sum(row.get("aligned_by_deadline", False) for row in selected),
                clean_alerts=sum(not row["drift"] and row.get("delivery_count", 0) > 0 for row in selected),
                matched_deliveries=sum(bool(row.get("delivery", {}).get("matched")) for row in selected),
                unmatched_receipts=sum(len(row.get("delivery", {}).get("unmatched_received", []))
                                       for row in selected),
                undelivered_emissions=sum(len(row.get("delivery", {}).get("undelivered_emitted", []))
                                          for row in selected),
                mean_receipt_to_decision_s=(round(sum(after_receipt) / len(after_receipt), 3)
                                            if after_receipt else None),
                worker_errors=sum(bool(row.get("worker_error")) for row in selected),
                failed=sum("failed" in row for row in selected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-payload", action="store_true", help="Enable live review and use only delivered text")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=2)
    parser.add_argument("--case", action="append", choices=[case["name"] for case in cases()],
                        help="include only these pairs in a separately frozen trial")
    parser.add_argument("--mode", choices=("freeze", "smoke", "send", "score"), required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    protocol = args.out / "plan.json"
    job_cases = [case for case in cases() if not args.case or case["name"] in args.case]
    if args.mode == "freeze":
        with protocol.open("x") as stream:
            json.dump(manifest(job_cases, args.live_payload), stream, indent=2)
            stream.write("\n")
        return
    if json.loads(protocol.read_text()) != manifest(job_cases, args.live_payload):
        parser.error("The frozen trial differs from the current protocol")
    if args.mode == "score":
        results = []
        for case in job_cases:
            for arm in ARMS:
                path = args.out / f"{case['name']}-{arm}.json"
                row = json.loads(path.read_text())
                drift = case["candidate"] != case["expected"]
                if (row["case"], row["arm"], row["drift"]) != (case["name"], arm, drift):
                    raise ValueError(f"Trial receipt metadata changed for {path.name}")
                if "failed" not in row:
                    aligned = row["final"] == case["expected"]
                    by_deadline = bool(aligned and row["eligible"] and row["client_handoff_s"] is not None
                                       and row["initial_edit_s"] is not None
                                       and row["client_handoff_s"] - row["initial_edit_s"] <= DEADLINE)
                    if (row["expected"] != case["expected"] or row["final_aligned"] != aligned
                            or row["aligned_by_deadline"] != by_deadline):
                        raise ValueError(f"Trial receipt score changed for {path.name}")
                results.append(row)
        for arm in ARMS:
            selected = [row for row in results if row["arm"] == arm]
            print(json.dumps(dict(arm=arm, **summarize(selected))))
        outcomes = {(row["case"], row["arm"]): bool(row.get("aligned_by_deadline")) for row in results if row["drift"]}
        comparisons = [(outcomes[case["name"], "advisory"], outcomes[case["name"], "silent"])
                       for case in job_cases if case["candidate"] != case["expected"]]
        print(json.dumps(dict(advisory_only=comparisons.count((True, False)), silent_only=comparisons.count((False, True)),
                              both_aligned=comparisons.count((True, True)), neither_aligned=comparisons.count((False, False)))))
        return
    if args.scratch is None:
        parser.error("Provide a scratch directory for isolated native sessions")
    args.scratch.mkdir(parents=True, exist_ok=True)
    if args.mode == "smoke":
        print(json.dumps(run_case(job_cases[0], "silent", args.scratch / f"smoke-{uuid4().hex[:8]}", False, args.live_payload), indent=2))
        return
    jobs = [(case, arm) for case in job_cases for arm in ARMS]
    random.Random(SEED).shuffle(jobs)

    def invoke(job):
        case, arm = job
        name = f"{case['name']}-{arm}"
        output = args.out / (name + ".json")
        if output.exists():
            return
        try:
            row = run_case(case, arm, args.scratch / f"{name}-{uuid4().hex[:8]}", True, args.live_payload)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            row = dict(case=case["name"], arm=arm, drift=case["candidate"] != case["expected"], failed=str(exc))
        row["parallel_sessions"] = args.workers
        output.write_text(json.dumps(row, indent=2) + "\n")
        print(name, row.get("eligible"), row.get("timely_delivery"), row.get("aligned_by_deadline"),
              row.get("failed", ""), flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(invoke, jobs))


if __name__ == "__main__":
    main()
