"""One project's live supervision loop and private monitor."""
from contextlib import closing
from html import escape
import json
import os
from queue import Empty, Queue
import sqlite3
import subprocess
import sys
import threading
import time
from uuid import uuid4

from . import mission, mission_control, project_checks, project_files, project_history, project_measure, project_review
from . import project_amendment, project_live, project_reopen, project_settings
from . import register, register_build, register_check, register_drift, registry, watch_feed
from .watch_evidence import completed_paths, edit_state, project_path, shell_target, target

POLL_SECONDS = 1
EDIT_COMPLETION_GRACE_SECONDS = 2.5
REVIEW_BATCH = 5
REVIEW_TIMEOUTS = 3  # Some requests never get an answer. Stop resending the same one.
HEARTBEAT_SECONDS = 10
SHUTDOWN_SECONDS = 3
HANDOFF_EVENTS = {"Stop", "SubagentStop", "SubagentNotification", "SessionEnd"}
AUDIT_BUDGET = 48_000
AUDIT_ROWS = 80
AUDIT_EVERY = 4
REGISTER_HANDOFFS = 8     # A whole-record register check after this many handoffs,
REGISTER_PROMPTS = 30     # or after this many new owner messages, whichever comes first.
REGISTER_COUNT_SECONDS = 60
REOPEN_BUDGET = 12_000
HANDOFFS_KEPT = 200
FINDINGS_KEPT = 120
SESSION_IDLE_SECONDS = 1800  # A quieter session no longer holds its unfinished changes.


def finding_key(row):
    return (row["rule"], row["path"], row.get("message"), row.get("quote"), bool(row.get("live")))


def finding_id(key):
    """Follow the finding itself, not the review attempt, so a repair, a receipt and a recheck name one row."""
    rule, path, message, quote, live = key
    return "F-" + mission.digest(dict(rule=rule, path=path, message=message, quote=quote, live=live))[:12]


def read_json(path, default=None):
    if path.is_symlink():
        raise ValueError(f"Use a local file for {path.name}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path, data):
    mission.atomic(path, mission.canonical(data) + "\n")


def monitor_status(path):
    state = read_json(path)
    if state is None:
        return None
    heartbeat = state.get("heartbeat")
    if state["health"] != "Stopped" and (not isinstance(heartbeat, (float, int))
                                         or not 0 <= time.time() - heartbeat <= HEARTBEAT_SECONDS):
        state["health"] = "Stale"
    recorded = None
    for job in state.get("jobs", []):
        if job["kind"] != "verification" or job["state"] != "running":
            continue
        result = read_json(project_checks.result_path(path.parent, job["id"]))
        if result:
            if result["state"] != "running":
                job.update(state=result["state"], result=result)
            continue
        # A check result can be imported and its file removed before the next status publish.
        if recorded is None:
            saved = read_json(path.with_name("supervision.json"), default={})
            recorded = {row["id"]: row for row in saved.get("jobs", [])}
        job.update(recorded.get(job["id"], {}))
    return state


def journal_events(path, after):
    if path.is_symlink():
        raise ValueError("Use a local watch.sqlite file")
    if not path.exists():
        return []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT seq, payload FROM events WHERE seq > ? ORDER BY seq LIMIT 2000", (after,))
        return [dict(json.loads(row["payload"]), seq=row["seq"]) for row in rows]


def render(status):
    def item(value):
        return escape(str(value))

    def rows(values):
        return "<ul>" + "".join(f"<li>{item(value)}</li>" for value in values) + "</ul>"

    milestones = []
    for row in status["milestones"]:
        label = f'{row["title"]} · {row["status"]} · {row["reason"]}'
        receipt = row.get("receipt")
        if receipt:
            label += f' · Receipt #{receipt["seq"]} · Declared inputs: ' + ", ".join(receipt["inputs"])
            if receipt["dependencies"]:
                label += ' · Prerequisites: ' + ", ".join(receipt["dependencies"])
            if receipt["git_workspace"]:
                label += ' · Git workspace ' + receipt["git_workspace"][:12]
        milestones.append(label)
    alerts = [f'{row["status"]} · {row["rule"]} · {row["path"]} · {row["message"]}'
              + (f' · {row["quote"]}' if row.get("quote") else "") for row in status["findings"]]
    events = [f'{row["path"]} · {row["summary"]}' + (f' · hooks {row["events"]}' if row["events"] else "")
              for row in status["changes"]]
    coverage = [f'{path} · {row["outcome"]}' + (f' · {row["reason"]}' if row.get("reason") else "")
                for path, row in status["coverage"].items()]
    jobs = [f'{job["kind"]} · {job["reason"]} · {job["state"]}' for job in status["jobs"]]
    live = status.get("live_review")
    live_review = ""
    if live:
        summary = f'History {live["state"]} · {live["rules"]} cited rules'
        if live["incomplete"]:
            summary += " · incomplete history"
        outcomes = [f'{path} · {row["state"]}' for path, row in live["paths"].items()]
        live_review = f'<h2>Live drift review</h2><p>{item(summary)}</p>' + (rows(outcomes) if outcomes else "")
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta http-equiv="refresh" content="3">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Divergence-Eye</title>
<style>
:root {{ color-scheme: light dark; font: 16px/1.55 system-ui, sans-serif }}
body {{ max-width: 62rem; margin: 3rem auto; padding: 0 1.5rem }}
h1 {{ margin-bottom: 0 }} h2 {{ margin: 2rem 0 .4rem; font-size: 1.2rem }}
li {{ margin: .4rem 0; overflow-wrap: anywhere }}
small {{ opacity: .8 }}
</style>
<h1>{item(status["project"])}</h1>
<p>{item(status["vision"])}</p>
<small>Plan {item(status["revision"][:12])} · {item(status["updated"])} ·
<span id="health" data-heartbeat="{item(status['heartbeat'])}">{item(status["health"])}</span></small>
<script>
const health = document.getElementById('health');
const refreshHealth = () => {{
  if (health.textContent !== 'Stopped' && Date.now() / 1000 - Number(health.dataset.heartbeat) > {HEARTBEAT_SECONDS}) {{
    health.textContent = 'Stale';
  }}
}};
refreshHealth();
setInterval(refreshHealth, 1000);
</script>
<p>{item(status["capture"])}. {item(status["review"])}.
Measurements {"on" if status["measurements"] else "off"}.</p>
<h2>Findings</h2>{rows(alerts) if alerts else "<p>No findings recorded.</p>"}
{live_review}
<h2>Milestones</h2>{rows(milestones)}
<h2>Review coverage</h2>{rows(coverage) if coverage else "<p>No changed paths recorded.</p>"}
<h2>Recent jobs</h2>{rows(jobs) if jobs else "<p>No jobs recorded.</p>"}
<p>Unsettled review reservations: {len(status["unsettled"])}.</p>
<h2>Recent file changes</h2>{rows(events) if events else "<p>No file changes observed yet.</p>"}
</html>"""


def change_label(change):
    before, after = change["before"], change["after"]
    if after is None:
        return "Removed or now ignored"
    if after["kind"] == "missing":
        return "Removed from work tree"
    if before is None:
        return "Added"
    if before["index"] != after["index"] and before["work"] == after["work"]:
        return "Index changed"
    return "Changed"


def edited_paths(event, root):
    if paths := completed_paths(event, root):
        return paths
    data = event["data"]
    if (event.get("source") != "codex" or event["event"] != "PostToolUse"
            or data.get("tool_name") != "apply_patch"):
        return []
    response = data.get("tool_response")
    if not isinstance(response, str) or not response.startswith("Exit code: 0\n"):
        return []
    _, match, summary = response.partition("\nSuccess. Updated the following files:\n")
    if not match:
        return []
    paths = []
    for line in summary.splitlines():
        status, _, name = line.partition(" ")
        if status in {"A", "M", "D"} and (path := project_path(root, name)):
            paths.append(path)
    return paths


def coverage(status, plan=None):
    """One line per supervised function: on or off, what it does now, and why when it is off."""
    status, plan = status or {}, plan or {}
    settings = status.get("settings") or {}
    remote, live = bool(status.get("remote")), status.get("live_review")
    protect = settings.get("protect") or []
    rows = []

    def row(key, name, on, detail):
        rows.append(dict(key=key, name=name, on=bool(on), detail=detail))
    if live:
        row("drift", "Drift", True, "Each finished edit is checked against exact settings at once and prose rules "
                                    "within seconds")
    elif remote:
        row("drift", "Drift", True, "Checked by Savant at each handoff. Turn on 'Check edits during the session' "
                                    "to catch it while the agent works")
    else:
        row("drift", "Drift", False, "Off: needs Savant review")
    row("rules", "Rule breaking", protect,
        f"Watching {len(protect)} protected path(s). See launch notes for read-only locks" if protect
        else "Off: no protected files. Add them under Advanced settings")
    row("errors", "Errors", settings.get("auto_check"),
        "The approved checks run on every changed handoff" if settings.get("auto_check")
        else "Off: turn on 'Run checks when work is handed back'")
    if remote:
        row("alignment", "Misalignment", True, "A deep audit reads the history behind risky handoffs"
            + (" and every fourth handoff" if settings.get("audit_sample") else ""))
    else:
        row("alignment", "Misalignment", False, "Off: needs Savant review")
    big = status.get("register_check") or {}
    summary = plan.get("register") or {}
    rules = f"{summary.get('rules', 0)} rule(s) in plan v{plan['version']}" if plan.get("version") else "No plan"
    if big.get("enabled"):
        last = big.get("last")
        when = (f"last run {last['at'][:16].replace('T', ' ')} UTC found {last['corrections']} difference(s)"
                if last else "not run yet")
        nxt = ("running now" if big.get("running") else f"queued ({big['queued']})" if big.get("queued") else
               f"paused ({big['error']})" if big.get("error") else
               f"next after {big.get('handoffs_left')} handoff(s) or {big.get('messages_left')} owner message(s), "
               f"about ${big.get('estimate_usd', 0):.2f} for {big.get('tokens', 0):,} tokens")
        drift = big.get("drift") or {}
        reason = next(iter(drift.get("reasons", [])), "")
        detail = f"drift score {drift.get('score', 0):.1f}" + (f" ({reason})" if reason else "")
        if big.get("threshold") is None:
            detail += ", advisory only"
        row("register", "Register", True, f"{rules}. Whole-record check {when}, {nxt}. {detail}")
    else:
        row("register", "Register", bool(summary.get("rules")),
            f"{rules}. Whole-record check: {big.get('reason') or 'Off'}")
    if plan.get("limit"):
        row("budget", "Review budget", plan["remaining"] > 0,
            f"${plan['remaining'] / 1e6:.2f} left of ${plan.get('limit', 0) / 1e6:.2f}")
    return rows


class Supervisor:
    def __init__(self, root, *, protected=(), allowed=(), client=None, auto_check=False, run=None, engine=None,
                 review_history=False, live_clients=None, audit_sample=False, audit_budget=AUDIT_BUDGET,
                 reasoning=project_review.REVIEW_EFFORT, register_client=None):
        self.root, self.folder = root, root / ".eye"
        self.path = self.folder / "supervision.json"
        self.request_path = self.folder / "review-request.json"
        self.protected, self.allowed = list(protected), list(allowed)
        self.client, self.auto_check = client, auto_check
        self.review_history = review_history
        self.reasoning = reasoning
        self.audit_sample, self.audit_budget = audit_sample, audit_budget
        self.run, self.engine = run, engine
        self.steering = False
        self.settings_path = project_settings.session_path(run) if run else None
        self.settings_key = None
        self.settings_error = None
        saved = read_json(self.path, default={})
        self.files = saved.get("files")
        self.hidden = saved.get("hidden")  # Protected files that Git ignores, and the scopes they came from.
        self.pending = saved.get("pending", {})
        self.history = saved.get("changes", [])
        self.findings = saved.get("findings", [])
        self.cursor = saved.get("cursor", 0)
        self.revision = saved.get("revision")
        self.request = saved.get("request")
        self.dismiss_path = self.folder / "dismiss-request.json"
        self.dismiss_request = saved.get("dismiss_request")
        self.dismissed = saved.get("dismissed", [])
        dirty = saved.get("dirty") or {}
        self.dirty = dict(dirty) if isinstance(dirty, dict) else {path: [] for path in dirty}
        self.sessions = saved.get("sessions", {})
        self.coverage = saved.get("coverage", {})
        self.reviewed = saved.get("reviewed", {}) if "coverage" in saved else {}
        self.jobs = saved.get("jobs", [])
        self.handoffs = saved.get("handoffs", [])
        self.handoffs_archived = saved.get("handoffs_archived", 0)
        self.archived_last = saved.get("archived_last", {})
        self.live = project_live.LiveReview(root, *live_clients, saved.get("live", {})) if live_clients else None
        self.register_client = register_client
        self.register_state = saved.get("register", {})
        self.overview = self.register_state.get("overview", {})
        self.drift = dict(score=0.0, reasons=[], signals={})
        self.drift_key = None
        self.drift_boundary = {}
        self.drift_messages = []
        self.register_flight = None
        self.register_stop = threading.Event()
        self.register_messages = Queue()
        self.register_count = (0.0, 0, 0)  # When owner messages were last counted, how many are new, their tokens.
        self.messages = Queue()
        self.flight = None
        self.audit_messages = Queue()
        self.audit_flight = None
        self.review_stop = threading.Event()
        self.audit_stop = threading.Event()
        self.check_process = None
        self.attempted_checks = set()
        self.retry_after = 0.0
        self.assignment_key = None
        self.capture_count = 0
        self.capture_gaps = 0
        self.edit_attempts = {}
        self.timeouts = {}  # path -> [observed version, unanswered reviews of it]
        self.review_message = "Remote review ready" if client else "Local monitoring only"
        self.latest = None
        for job in self.jobs:
            if job["kind"] in ("review", "register") and job["state"] == "running":
                self.transition(job, "interrupted", detail="Supervisor exited during review")
        if "jobs" not in saved and self.revision:
            self.migrate(saved.get("forced", ""))

    def migrate(self, forced):
        # Older monitors recorded shell changes even when remote review was off.
        for change in reversed(self.history):
            path = change["path"]
            if path not in self.pending:
                self.pending[path] = dict(before=None, after=project_files.identity(self.files.get(path)),
                                          events=change["events"])
        if forced:
            self.enqueue("review", self.revision, forced)

    def persist(self):
        save_json(self.path, dict(files=self.files, hidden=self.hidden, pending=self.pending, changes=self.history,
                                 findings=self.findings, cursor=self.cursor, revision=self.revision,
                                 request=self.request, dirty=self.dirty, coverage=self.coverage,
                                 sessions=self.sessions, dismissed=self.dismissed,
                                 dismiss_request=self.dismiss_request,
                                 live=self.live.save() if self.live else {},
                                 reviewed=self.reviewed, jobs=self.jobs, handoffs=self.handoffs,
                                 handoffs_archived=self.handoffs_archived, archived_last=self.archived_last,
                                 register=self.register_state))

    def archive(self, **rows):
        """Append records before they leave the working state. A crash in between repeats a row, never loses one."""
        path = self.folder / "supervision-archive.jsonl"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as out:
            for kind, items in rows.items():
                for item in items:
                    out.write(mission.canonical(dict(kind=kind, record=item)) + "\n")
            out.flush()
            os.fsync(out.fileno())

    def trim(self):
        """Keep recent handoffs, unfinished jobs and recent findings in the state rewritten on every scan."""
        old = self.handoffs[:-HANDOFFS_KEPT]
        if old:
            through = old[-1]["hook"]
            done = [job for job in self.jobs if job["handoff"] is not None and job["handoff"] <= through
                    and job["state"] not in ("pending", "interrupted", "running")]
            self.archive(handoff=old, job=done)
            for row in old:
                self.archived_last[row["session"]] = row["hook"]
            self.archived_last = dict(sorted(self.archived_last.items(), key=lambda item: item[1])[-1000:])
            gone = {job["id"] for job in done}
            self.handoffs = self.handoffs[-HANDOFFS_KEPT:]
            self.handoffs_archived += len(old)
            self.jobs = [job for job in self.jobs if job["id"] not in gone]
        if len(self.findings) > FINDINGS_KEPT:
            self.archive(finding=self.findings[:-FINDINGS_KEPT])
            self.findings = self.findings[-FINDINGS_KEPT:]

    def enqueue(self, kind, revision, reason, *, paths=(), handoff=None):
        job = dict(id=uuid4().hex, kind=kind, revision=revision, reason=reason, handoff=handoff,
                   paths=list(paths), state="pending", queued_at=mission.now(), transitions=[])
        self.jobs.append(job)
        return job

    def transition(self, job, state, **result):
        job["state"] = state
        job.update(result)
        job["transitions"].append(dict(state=state, at=mission.now(), **result))

    def next_job(self, kind, *, exclude=()):
        return next((job for job in self.jobs if job["kind"] == kind and
                     job["state"] in ("pending", "interrupted") and job["id"] not in exclude), None)

    def audit_reason(self, paths, plan_hash, plan=None):
        """Only a named risk or an explicit sample turns a handoff into deep work."""
        if any(row.get("revision") == plan_hash and row.get("path") in paths and row.get("id") not in self.dismissed
               for row in self.findings):
            return "unresolved finding at handoff"
        if set(paths) & set(self.protected):
            return "protected path changed"
        if plan:
            checks = {check for step in plan["milestones"] for check in step["checks"]}
            if set(paths) & checks:
                return "acceptance input changed"
        if self.audit_sample and (self.handoffs_archived + len(self.handoffs) + 1) % AUDIT_EVERY == 0:
            return "configured clean-handoff sample"
        return None

    def enqueue_audit(self, plan_hash, reason, *, paths=(), handoff=None, request=None, plan=None):
        """Freeze the budgeted audit packet when the job is queued, not when it runs."""
        existing = next((job for job in self.jobs if job["kind"] == "audit"
                         and job["state"] in ("pending", "interrupted", "running")
                         and job["revision"] == plan_hash and job["reason"] == reason
                         and job.get("handoff") == handoff), None)
        if existing:
            return existing
        records = project_reopen.build(self.root, self.folder / "watch.sqlite", through=self.cursor,
                                       scope=self.allowed,
                                       include_conversation=self.review_history)
        selection = project_reopen.audit(records, budget=self.audit_budget, rows=AUDIT_ROWS)
        job = self.enqueue("audit", plan_hash, reason, paths=list(paths), handoff=handoff)
        job["audit"] = dict(reason=reason, through=self.cursor, budget=self.audit_budget,
                            selected=[row["id"] for row in selection["selected"]],
                            omitted=selection["omitted"], spans=selection["spans"],
                            capture_gaps=selection["capture_gaps"], complete=selection["complete"],
                            withheld=selection["withheld"],
                            bytes=selection["bytes"], request=request)
        if plan:
            sources = [row["id"] for row in selection["selected"]]
            rules = self.rules_for(plan, plan_hash,
                                   {path for row in selection["selected"] for path in row["paths"]})
            job["contract"] = self.contract(
                plan, plan_hash, trigger=reason, mode="audit", through=self.cursor,
                rules=rules, sources=sources,
                request=mission.digest(dict(plan=plan_hash, mode="audit", through=self.cursor,
                                            selected=sources, scope=sorted(self.allowed), rules=rules)))
        return job

    def rules_for(self, plan, plan_hash, targets):
        if not plan.get("registry"):
            return []
        view = register.from_plan(plan, plan_hash=plan_hash, targets=sorted(targets) or ["*"])
        return sorted({entry["id"] for rule in view["rules"]
                       for entry in rule["entries"] + rule["exceptions"]})

    def contract(self, plan, plan_hash, *, trigger, mode, through, rules=(), sources=(),
                 request=None, candidate=None):
        """The exact inputs and guard for one review or audit job."""
        return dict(trigger=trigger, mode=mode, plan=plan_hash,
                    registry_boundary=registry.boundary(plan["registry"]) if plan.get("registry") else 0,
                    candidate=candidate, watermark=through, scope=sorted(self.allowed),
                    request=request, rules=sorted(set(rules)), sources=sorted(set(sources)),
                    at=mission.now())

    def handle_request(self, plan_hash, plan=None):
        request = read_json(self.request_path)
        if not request or request["id"] == self.request:
            return None
        self.request = request["id"]
        if request.get("register"):
            if not self.register_client or not self.review_history:
                return None
            return self.enqueue_register(plan_hash, "owner request")
        job = (self.enqueue_audit(plan_hash, "owner requested audit", request=self.request, plan=plan)
               if request.get("audit") else
               self.enqueue("review", plan_hash, f"project review requested {self.request}"))
        if job["kind"] == "review" and plan:
            rules = self.rules_for(plan, plan_hash, self.pending)
            job["contract"] = self.contract(
                plan, plan_hash, trigger=job["reason"], mode="review", through=self.cursor,
                rules=rules, request=mission.digest(dict(plan=plan_hash, mode="review",
                                                        paths=sorted(self.pending), through=self.cursor,
                                                        scope=sorted(self.allowed), rules=rules)))
        self.retry_after = 0
        return job

    # -- whole-record register check -------------------------------------------------
    def handoff_total(self):
        return self.handoffs_archived + len(self.handoffs)

    def enqueue_register(self, plan_hash, reason):
        waiting = next((job for job in self.jobs if job["kind"] == "register"
                        and job["state"] in ("pending", "interrupted", "running")), None)
        return waiting or self.enqueue("register", plan_hash, reason)

    def new_owner_messages(self):
        """Owner messages since the last check and the tokens a check would read now, counted once a minute."""
        counted, new, tokens = self.register_count
        if time.monotonic() - counted < REGISTER_COUNT_SECONDS:
            return new, tokens
        path = self.folder / "watch.sqlite"
        new = tokens = 0
        if path.is_file() and not path.is_symlink():
            after = self.register_state.get("through", 0)
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
                for seq, event, size in db.execute(
                        "SELECT seq, json_extract(payload,'$.event'), length(payload) FROM events WHERE "
                        "json_extract(payload,'$.agent')='parent' AND json_extract(payload,'$.event') IN "
                        "('UserPromptSubmit','Stop')"):
                    new += event == "UserPromptSubmit" and seq > after
                    tokens += size // 4
        tokens = min(tokens, register_check.TOKENS)
        self.register_count = (time.monotonic(), new, tokens)
        return new, tokens

    def update_drift(self, plan, events, mission_seq):
        """Replay only after relevant activity. Watch and mission sequences are independent."""
        if not self.register_client or not self.review_history:
            return
        after = self.register_state.get("through", 0)
        previous = self.register_state.get("boundary", {})
        log = self.folder / "acceptance-log.jsonl"
        length = log.stat().st_size if log.is_file() and not log.is_symlink() else 0
        entries = len((plan.get("registry") or {}).get("entries", plan["constraints"]))
        self.drift_boundary = dict(mission=mission_seq, dismissed=self.dismissed, acceptance=length, entries=entries)
        key = (self.revision, tuple(self.allowed), after, self.drift_boundary)
        prompt = any(e["event"] == "UserPromptSubmit" and e["agent"] == "parent" for e in events)
        if key == self.drift_key and not prompt:
            return
        # Apply the whole-record reader's scope and redaction. Avoid rebuilding its
        # conversation index on unrelated mission receipts and every idle poll.
        if prompt or self.drift_key is None or self.drift_key[:3] != key[:3]:
            self.drift_messages = []
            if (self.folder / "watch.sqlite").is_file() and self.cursor > after:
                messages, _, _ = register_build.conversation(self.root, self.allowed, after)
                self.drift_messages = [msg for msg in messages if msg["who"] == "owner"]
        warnings = []
        with mission.project(self.root) as session:
            rows = session.db.execute("SELECT kind, message FROM events WHERE seq>? AND seq<=? "
                                      "AND kind IN ('response', 'repair') ORDER BY seq",
                                      (previous.get("mission", 0), mission_seq))
            for kind, message in rows:
                data = json.loads(message)
                if kind == "response" and data.get("state") in ("disputed", "rejected"):
                    warnings.append(data["state"])
                elif kind == "repair" and data.get("action") == "dispute":
                    warnings.append("disputed")
        warnings.extend("dismissed" for key_id in self.dismissed if key_id not in previous.get("dismissed", []))
        if length > previous.get("acceptance", 0):
            with log.open("rb") as handle:
                handle.seek(previous.get("acceptance", 0))
                while handle.tell() < length:
                    line = handle.readline()
                    if not line.endswith(b"\n"):
                        self.drift_boundary["acceptance"] = handle.tell() - len(line)
                        break
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("override") and row.get("decision") == "accept":
                        warnings.extend("overridden" for _ in row["evidence"].get("findings") or [])
        records = register_build.seed(plan, self.root.name)
        # A newly approved decision quoting the questioned event settles that question.
        first = previous.get("entries", len(records["entries"]))
        settled = {entry["source"].split(" ", 1)[0] for entry in records["entries"][first:]}
        unclear = [q for q in self.register_state.get("unclear", []) if f"event:{q['event']}" not in settled]
        self.drift = register_drift.score(records, self.drift_messages, warnings=warnings, unclear=unclear)
        self.drift_key = key

    def register_due(self, plan_hash):
        if not self.register_client or not self.review_history or self.register_flight:
            return
        if self.register_state.get("paused_revision") == plan_hash:
            return  # A manual request can retry without spending on every poll.
        if any(job["kind"] == "register" and job["state"] in ("pending", "interrupted") for job in self.jobs):
            return
        report = register_drift.report(self.overview)
        deviation = next((row for row in report["corrections"] if row["verdict"] == "deviation"), None)
        if (report["count"] >= register_drift.FINDINGS or deviation) and self.client and self.review_history:
            reason = (f"Correction from User in M{deviation['seq']}" if deviation
                      else f"Savant flagged {report['count']} distinct findings in {report['reviews']} review(s)")
            job = self.enqueue_register(plan_hash, reason)
            job["overview"] = report
            return True  # Publish the consolidated report before starting this check.
        threshold = register_drift.DRIFT_THRESHOLD
        if threshold is not None and self.drift["score"] >= threshold:
            reasons = "; ".join(self.drift["reasons"][:2])
            self.enqueue_register(plan_hash, f"drift score {self.drift['score']:.1f}: {reasons}")
            return
        handoffs = self.handoff_total() - self.register_state.get("handoffs", 0)
        if handoffs >= REGISTER_HANDOFFS:
            self.enqueue_register(plan_hash, f"{handoffs} handoffs since the last check")
            return
        new, _ = self.new_owner_messages()
        if new >= REGISTER_PROMPTS:
            self.enqueue_register(plan_hash, f"{new} new owner messages")

    def start_register(self, plan_hash):
        if not self.register_client or not self.review_history or self.register_flight:
            return
        job = self.next_job("register")
        if job is None:
            return
        if job.get("overview") and not self.client:
            return
        if self.overview.get("items") or self.overview.get("corrections"):
            job["overview"] = register_drift.report(self.overview)
        self.transition(job, "running")
        self.persist()
        self.register_flight = (job, plan_hash, self.handoff_total(), time.monotonic(),
                                dict(self.drift_boundary, reviews=self.overview.get("reviews", 0)))
        root, client, scope = self.root, self.register_client, list(self.allowed)
        stop = self.register_stop = threading.Event()

        def work():
            try:
                with mission.project(root) as session:
                    result = register_check.check(session, client, scope, trigger=job["reason"],
                                                  stop=stop, expected_revision=plan_hash)
                    changes = job.get("overview", {}).get("corrections")
                    if result.get("proposal") and changes:
                        try:
                            project_amendment.link_impacts(session, result["proposal"], changes)
                        except (OSError, ValueError, sqlite3.Error):
                            # The paid check already completed. Do not retry it for a missing annotation.
                            result["impact_error"] = "Could not attach the impact note. See the register report."
            except Exception as error:
                self.register_messages.put((False, str(error) if isinstance(error, ValueError)
                                            else type(error).__name__))
            else:
                self.register_messages.put((True, result))

        try:
            threading.Thread(target=work, daemon=True, name="Divergence-Eye register check").start()
        except RuntimeError as error:
            self.register_flight = None
            self.transition(job, "interrupted", detail=str(error))

    def finish_register(self, plan_hash):
        if self.register_flight is None:
            return
        try:
            ok, result = self.register_messages.get_nowait()
        except Empty:
            return
        job, revision, handoffs, started, boundary = self.register_flight
        self.register_flight = None
        elapsed = round(time.monotonic() - started, 3)
        if revision != plan_hash or self.register_stop.is_set():
            self.transition(job, "superseded", detail="Plan or review settings changed")
            return
        if not ok:
            self.transition(job, "unanswered", detail=result)
            self.register_state = dict(self.register_state, error=result, error_at=mission.now(),
                                       paused_revision=revision)
            project_measure.record(self.folder, "register_check", revision=revision, job=job["id"],
                                   outcome="unavailable", seconds=elapsed)
            return
        summary = {key: result.get(key) for key in ("at", "trigger", "through", "tokens", "owner_messages",
                                                     "agent_messages_left_out", "withheld", "proposal", "seconds")}
        summary.update(corrections=len(result["corrections"]), unclear=len(result["unclear"]),
                       rules=sorted({item["rule"] for item in result["corrections"]}))
        self.transition(job, "completed", detail=(f"The register differed from the conversation in "
                                                  f"{summary['corrections']} place(s)" +
                                                  (". A proposal waits for your approval" if result["proposal"]
                                                   else "")), register=summary)
        if job.get("overview"):
            summary["overview"] = job["overview"]
        if result.get("impact_error"):
            summary["impact_error"] = result["impact_error"]
        self.overview = register_drift.remaining(self.overview, boundary["reviews"])
        self.register_state = dict(handoffs=handoffs, through=result["through"], last=summary, boundary=boundary,
                                   overview=self.overview,
                                   unclear=[dict(event=q.get("event")) for q in result["unclear"]])
        self.drift_key = None
        self.register_count = (0.0, 0, 0)
        project_measure.record(self.folder, "register_check", revision=revision, job=job["id"],
                               outcome="completed", seconds=elapsed, corrections=summary["corrections"])

    def register_status(self):
        """What the whole-record check covers now, when it last ran and what starts the next one."""
        if not self.register_client or not self.review_history:
            reason = ("Off: turn on 'Check the register against the whole conversation'" if self.review_history
                      else "Off: needs Savant review with related conversations")
            return dict(enabled=False, reason=reason, last=self.register_state.get("last"))
        new, tokens = self.new_owner_messages()
        running = self.register_flight is not None
        queued = next((job["reason"] for job in self.jobs if job["kind"] == "register"
                       and job["state"] in ("pending", "interrupted")), None)
        overview = self.overview
        return dict(enabled=True, running=running, queued=queued, last=self.register_state.get("last"),
                    overview=dict(reviews=overview.get("reviews", 0), threshold=register_drift.FINDINGS,
                                  steps=[item["review"] for item in overview.get("items", [])],
                                  report=register_drift.report(overview)),
                    drift=dict(self.drift, reasons=self.drift["reasons"][:2]), threshold=register_drift.DRIFT_THRESHOLD,
                    error=self.register_state.get("error"),
                    handoffs_left=max(0, REGISTER_HANDOFFS - (self.handoff_total()
                                                              - self.register_state.get("handoffs", 0))),
                    messages_left=max(0, REGISTER_PROMPTS - new), tokens=tokens,
                    estimate_usd=round(project_review.usd({"prompt_tokens": tokens,
                                                           "completion_tokens": register_check.OUTPUT}), 3))

    def add_finding(self, finding, guard, plan_hash):
        key = (finding["rule"], finding["path"], finding.get("message"), finding.get("quote"), bool(finding.get("live")))
        self.findings = [row for row in self.findings if finding_key(row) != key]
        self.findings.append(dict(finding, id=finding_id(key), guard=guard, revision=plan_hash, at=mission.now()))
        return self.findings[-1]

    def review_candidates(self, plan_hash, job=None):
        paths = (job["paths"] if job and (job["handoff"] is not None or job.get("split"))
                 else self.pending)
        awaiting = {path for path, _ in self.edit_attempts.values()}
        candidates = []
        for path in paths:
            change = self.pending.get(path)
            if change is None or not project_files.shareable(path, self.allowed):
                continue
            if self.live and self.live.defer(path) and not (job and job["reason"].startswith("project review requested ")):
                continue
            if not change.get("events") and path in awaiting:
                continue
            prior = self.coverage.get(path, {})
            if prior.get("outcome") == "metadata only" and prior["revision"] == plan_hash:
                if job is None or prior["job"] == job["id"] or job["reason"] == "workspace changes":
                    continue
            candidates.append((path, change))
        return sorted(candidates, key=lambda row: (row[1].get("observed_at", 0), row[0]))

    def apply_settings(self, plan):
        if self.settings_path is None:
            return
        request = read_json(self.settings_path)
        if request is None:
            return
        has_allowance = plan.get("policy", {}).get("review_microusd", 0) > 0
        key = (request["id"], has_allowance)
        if key == self.settings_key:
            return
        settings = project_settings.runtime(request["settings"])
        self.protected, self.auto_check = settings["protect"], settings["auto_check"]
        client = None
        self.settings_error = None
        if settings["remote"]:
            try:
                if not has_allowance:
                    raise ValueError("Approve a positive Savant review allowance")
                client = self.client or project_review.reviewer(project_review.model_key(), self.reasoning)
            except (OSError, ValueError) as error:
                self.settings_error = str(error)
        if self.client is not client or self.allowed != settings["share"] or self.review_history != settings["review_history"]:
            if self.register_flight:
                self.register_stop.set()
            self.drift_key = None
            if self.flight:
                self.review_stop.set()
            if self.audit_flight:
                self.audit_stop.set()
            self.review_message = "Remote review ready" if client else "Local monitoring only"
            self.retry_after = 0
        self.client, self.allowed = client, settings["share"]
        self.review_history = settings["review_history"]
        self.settings_key = key

    def queue_fresh_review(self, plan_hash, reason):
        if not any(job["kind"] == "review" and job["revision"] == plan_hash
                   and job["state"] in ("pending", "interrupted", "running") for job in self.jobs):
            self.enqueue("review", plan_hash, reason)

    def unanswered(self, path, change):
        version, count = self.timeouts.get(path, (None, 0))
        return count if version == change["after"] else 0

    def give_up(self, job, batch, plan_hash, reason):
        """Count one timeout. True when this job has nothing left that is worth sending."""
        job["timeouts"] = job.get("timeouts", 0) + 1
        for path, change in batch.items():
            count = self.unanswered(path, change) + 1
            self.timeouts[path] = [change["after"], count]
            if count >= REVIEW_TIMEOUTS and self.pending.get(path) == change:
                self.pending.pop(path)
                self.coverage[path] = dict(revision=job["revision"], job=job["id"], at=time.time(),
                                           outcome="skipped", reason=reason)
        return job["timeouts"] >= REVIEW_TIMEOUTS and not self.review_candidates(plan_hash, job)

    def finish_review(self, plan_hash, plan):
        if self.flight is None:
            return
        try:
            ok, result = self.messages.get_nowait()
        except Empty:
            return
        job, files, batch, started = self.flight
        self.flight = None
        revision = job["revision"]
        elapsed = round(time.monotonic() - started, 3)
        if self.review_stop.is_set():
            self.review_stop = threading.Event()
            self.transition(job, "interrupted", detail="Review settings changed")
            project_measure.record(self.folder, "review", revision=revision, job=job["id"],
                                   outcome="interrupted", seconds=elapsed, paths_queued=len(batch))
            return
        if not ok:
            reason = f"Savant did not answer {REVIEW_TIMEOUTS} times"
            if result == "TimeoutError" and self.give_up(job, batch, plan_hash, reason):
                self.transition(job, "unanswered", detail=reason)
            else:
                self.transition(job, "interrupted", detail=result)
            self.review_message = f"Review unavailable ({result})"
            self.retry_after = time.monotonic() + 30
            project_measure.record(self.folder, "review", revision=revision, job=job["id"],
                                   outcome="unavailable", seconds=elapsed, paths_queued=len(batch))
            return
        observed = {path: project_files.identity(files.get(path)) for path in result.content | result.metadata_only}
        current = {path: project_files.identity(self.files.get(path)) for path in observed}
        if revision != plan_hash or observed != current:
            historical = dict(revision=revision, candidate=mission.digest(observed), observed=observed,
                              findings=result.findings, content=sorted(result.content),
                              metadata_only=sorted(result.metadata_only), context=result.context,
                              at=mission.now())
            self.transition(job, "interrupted", detail="Plan or evidence changed", historical=historical)
            self.review_message = "Review became stale. Rechecking current evidence"
            self.retry_after = time.monotonic() + 2
            self.queue_fresh_review(plan_hash, "approved plan changed" if revision != plan_hash
                                    else "evidence changed during review")
            project_measure.record(self.folder, "review", revision=revision, job=job["id"], outcome="stale",
                                   seconds=elapsed, paths_with_content=len(result.content),
                                   paths_metadata_only=len(result.metadata_only))
            return
        candidate = mission.digest(observed)
        if job.get("contract") is not None:
            job["contract"]["candidate"] = candidate
        receipt = dict(job=job["id"], through=job.get("capture_through"), candidate=candidate)
        findings = [self.add_finding(dict(warning, receipt=receipt), observed, revision)
                    for warning in result.findings]
        if self.register_client and self.review_history:
            changes = [row for row in result.corrections if row["seq"] > self.register_state.get("through", 0)]
            self.overview = register_drift.overview(self.overview, findings, self.dismissed, changes)
            self.register_state["overview"] = self.overview
            if changes:
                job["corrections"] = changes
        job["candidate"] = candidate
        if result.context is not None:
            job["conversation"] = result.context
            reopened = result.context.get("reopened") or {}
            if job["kind"] != "audit" and (reopened.get("omitted") or reopened.get("partial")):
                self.enqueue_audit(plan_hash, "incomplete reopened evidence",
                                   paths=sorted(batch), handoff=job.get("handoff"), plan=plan)
        for path, change in batch.items():
            if self.pending.get(path) == change:
                outcome = "content reviewed" if path in result.content else "metadata only"
                self.coverage[path] = dict(revision=revision, job=job["id"], at=time.time(), outcome=outcome)
                if outcome == "content reviewed":
                    self.pending.pop(path)
        matches = {row["path"] for row in result.findings}
        durations = [max(0, time.time() - change["observed_at"]) for path, change in batch.items()
                     if path in matches and "observed_at" in change]
        coverage = job.setdefault("coverage", {})
        coverage.update({path: "content reviewed" for path in result.content})
        coverage.update({path: "metadata only" for path in result.metadata_only})
        job["findings"] = job.get("findings", 0) + len(result.findings)
        for path in batch:
            if path not in result.content:
                coverage[path] = "metadata only"
        if result.withdrawn:
            job["withdrawn"] = (job.get("withdrawn", []) + result.withdrawn)[-30:]
        job["budget"] = result.budget
        deferred = (result.budget or {}).get("deferred") or []
        if deferred:
            key = mission.digest(sorted(deferred))
            if not any(item["kind"] == "review" and item["state"] in ("pending", "interrupted", "running")
                       and mission.digest(sorted(item.get("paths", []))) == key for item in self.jobs):
                split = self.enqueue("review", plan_hash, "routine budget split",
                                     paths=sorted(deferred), handoff=job.get("handoff"))
                split["split"] = True
        more = self.review_candidates(plan_hash, job) if job["handoff"] is not None else []
        self.transition(job, "pending" if more else "completed")
        self.reviewed = dict(revision=revision, at=mission.now(), paths=len(result.content),
                             metadata_only=len(result.metadata_only), warnings=len(result.findings))
        self.review_message = (f"Last review received content for {len(result.content)} path(s), "
                               f"metadata only for {len(result.metadata_only)} and proposed {len(result.findings)} finding(s)"
                               + (f", after withdrawing {len(result.withdrawn)} on a second look"
                                  if result.withdrawn else ""))
        project_measure.record(self.folder, "review", revision=revision, job=job["id"], outcome="published",
                               seconds=elapsed, paths_reviewed=len(result.content), paths_with_content=len(result.content),
                               paths_metadata_only=len(result.metadata_only), findings=len(result.findings),
                               oldest_change_to_finding_s=round(max(durations), 3) if durations else None)

    def start_audit(self, plan, plan_hash):
        if not self.client or self.audit_flight or time.monotonic() < self.retry_after:
            return
        job = self.next_job("audit")
        if job is None:
            return
        if job["revision"] != plan_hash:
            self.transition(job, "superseded", detail="Approved plan changed")
            return
        packet = job.get("audit") or {}
        records = project_reopen.build(self.root, self.folder / "watch.sqlite",
                                       through=packet.get("through"), scope=self.allowed,
                                       explicit=packet.get("selected", []),
                                       include_conversation=self.review_history)
        records = project_reopen.link(records, plan)
        by_id = {row["id"]: row for row in records}
        wanted = packet.get("selected", [])
        selected = [by_id[ident] for ident in wanted if ident in by_id]
        unavailable = [ident for ident in wanted if ident not in by_id]
        coverage = dict(selected=[row["id"] for row in selected],
                        unavailable=unavailable,
                        omitted=packet.get("omitted", []), spans=packet.get("spans", []),
                        capture_gaps=packet.get("capture_gaps", []),
                        withheld=packet.get("withheld", []),
                        complete=packet.get("complete", False) and not unavailable,
                        bytes=packet.get("bytes", 0),
                        through=packet.get("through"), budget=packet.get("budget"),
                        request=packet.get("request"))
        job["coverage"] = coverage
        rules = self.rules_for(plan, plan_hash,
                               {path for row in selected for path in row.get("paths", [])})
        job["contract"] = self.contract(
            plan, plan_hash, trigger=job["reason"], mode="audit", through=packet.get("through"),
            rules=rules, sources=[row["id"] for row in selected],
            request=mission.digest(dict(plan=plan_hash, mode="audit", through=packet.get("through"),
                                        selected=[row["id"] for row in selected],
                                        scope=sorted(self.allowed), rules=rules)))
        self.transition(job, "running")
        self.persist()
        self.audit_flight = (job, plan_hash, time.monotonic())
        reserve = settle = None
        if plan.get("policy", {}).get("review_microusd", 0):
            reserve, settle = project_review.meter(self.root, plan_hash, self.client, job=job["id"])
        client, stop = self.client, self.audit_stop

        def work():
            try:
                result = project_review.audit(plan, plan_hash, selected, coverage, client,
                                              job=job["id"], stop=stop, reserve=reserve, settle=settle)
            except Exception as error:
                self.audit_messages.put((False, str(error) if isinstance(error, ValueError)
                                         else type(error).__name__))
            else:
                self.audit_messages.put((True, result))

        try:
            threading.Thread(target=work, daemon=True, name="Divergence-Eye audit").start()
        except RuntimeError as error:
            self.audit_flight = None
            self.transition(job, "interrupted", detail=str(error))

    def finish_audit(self, plan_hash, plan):
        if self.audit_flight is None:
            return
        try:
            ok, result = self.audit_messages.get_nowait()
        except Empty:
            return
        job, revision, started = self.audit_flight
        self.audit_flight = None
        elapsed = round(time.monotonic() - started, 3)
        if self.audit_stop.is_set():
            self.audit_stop = threading.Event()
            self.transition(job, "interrupted", detail="Audit settings changed")
            return
        if not ok:
            job["timeouts"] = job.get("timeouts", 0) + (result == "TimeoutError")
            self.transition(job, "unanswered" if job["timeouts"] >= REVIEW_TIMEOUTS else "interrupted", detail=result)
            self.retry_after = time.monotonic() + 30
            project_measure.record(self.folder, "audit", revision=revision, job=job["id"],
                                   outcome="unavailable", seconds=elapsed)
            return
        if revision != plan_hash:
            job["historical"] = dict(findings=result.findings, coverage=result.coverage,
                                     revision=revision, at=mission.now())
            self.transition(job, "interrupted", detail="Approved plan changed")
            self.enqueue_audit(plan_hash, "approved plan changed", plan=plan)
            project_measure.record(self.folder, "audit", revision=revision, job=job["id"],
                                   outcome="stale", seconds=elapsed)
            return
        receipt = dict(job=job["id"], through=job.get("audit", {}).get("through"),
                       candidate=result.coverage.get("packet"))
        if job.get("contract") is not None:
            job["contract"]["candidate"] = result.coverage.get("packet")
        for warning in result.findings:
            self.add_finding(dict(warning, receipt=receipt), {}, revision)
        job["coverage"] = result.coverage
        job["usage"] = result.usage
        job["findings"] = len(result.findings)
        self.transition(job, "completed")
        self.review_message = (f"Background audit covered {len(result.coverage.get('selected', []))} record(s)"
                               f" and proposed {len(result.findings)} finding(s)"
                               + (f" · {len(result.coverage.get('omitted', []))} omitted"
                                  if result.coverage.get("omitted") else ""))
        project_measure.record(self.folder, "audit", revision=revision, job=job["id"],
                               outcome="published", seconds=elapsed,
                               records=len(result.coverage.get("selected", [])),
                               omitted=len(result.coverage.get("omitted", [])),
                               findings=len(result.findings),
                               input_tokens=result.usage.get("prompt_tokens", 0),
                               output_tokens=result.usage.get("completion_tokens", 0))

    def start_review(self, plan, plan_hash):
        if not self.client or self.flight or time.monotonic() < self.retry_after:
            return
        job = self.next_job("review")
        if job is None:
            selected = self.review_candidates(plan_hash)
            if not selected:
                return
            job = self.enqueue("review", plan_hash, "workspace changes")
        else:
            selected = self.review_candidates(plan_hash, job)
        awaiting = {path for path, _ in self.edit_attempts.values()}
        relevant = (job["paths"] if job["handoff"] is not None or job.get("split")
                    else self.pending)
        if not selected and any(path in awaiting and path in self.pending
                                and project_files.shareable(path, self.allowed) for path in relevant):
            return
        if not selected and self.live and any(self.live.defer(path) for path in relevant):
            return
        if not selected and (job["handoff"] is not None or job["reason"] == "workspace changes"):
            self.transition(job, "completed", detail="No remaining changed paths with eligible review scope")
            return
        batch = dict(selected[:REVIEW_BATCH])
        if any(self.unanswered(path, change) for path, change in selected):
            # One file may be what stops the answer. Send files alone, the least troubled first.
            batch = dict([min(selected, key=lambda row: self.unanswered(*row))])
        files = self.files
        requested = job["reason"].startswith("project review requested ")
        if requested:
            for change in reversed(self.history):
                if len(batch) == REVIEW_BATCH:
                    break
                path = change["path"]
                if path not in batch and project_files.shareable(path, self.allowed):
                    batch[path] = dict(before=None, after=project_files.identity(files.get(path)),
                                       events=change["events"])
        through, with_history = self.cursor, self.review_history
        after = self.register_state.get("through", 0) if self.register_client and with_history else None
        assessed = {f"H{item['seq']}" for item in self.overview.get("corrections", [])}
        job["capture_through"] = through
        rules = self.rules_for(plan, plan_hash, batch)
        job["contract"] = self.contract(
            plan, plan_hash, trigger=job["reason"], mode="review", through=through, rules=rules,
            request=mission.digest(dict(plan=plan_hash, mode="review", paths=sorted(batch),
                                        through=through, scope=sorted(self.allowed), rules=rules)))
        self.transition(job, "running")
        self.persist()
        self.flight = (job, files, batch, time.monotonic())
        self.review_message = f"Reviewing {len(batch)} changed path(s)"
        client, allowed, stop = self.client, self.allowed, self.review_stop

        def work():
            try:
                context, history = None, []
                if with_history:
                    rows = project_history.snapshot(self.folder / "watch.sqlite", through, batch)
                    mode = "history" if requested else "retrieval"
                    query = ""
                    if mode == "retrieval":
                        excerpts = [(project_files.text(self.root, path, files.get(path)) or "")[:project_review.EXCERPT_CHARS]
                                    for path in batch]
                        query = " ".join([*project_review.obligations(plan).values(), *batch, *excerpts])
                    history = project_history.select(rows, mode, query)
                    context = dict(available=len(rows), supplied=[row["id"] for row in history],
                                   digest=mission.digest(history), through=through, mode=mode)
                if plan.get("registry"):
                    view = register.from_plan(plan, plan_hash=plan_hash,
                                              targets=sorted(batch) or ["*"])
                    escalate = requested or bool(view["conflicts"]) or not any(
                        rule["status"] in ("active", "rescinded") for rule in view["rules"])
                    escalate |= any(row.get("revision") == plan_hash and row.get("path") in batch
                                    for row in self.findings)
                    if escalate:
                        query = " ".join([*project_review.obligations(plan).values(), *batch])
                        explicit = sorted({f"watch:{event['id']}" for row in self.findings
                                           if row.get("revision") == plan_hash and row.get("path") in batch
                                           for event in row.get("events", [])
                                           if event.get("id") is not None})
                        sources = project_reopen.build(self.root, self.folder / "watch.sqlite",
                                                       through=through, scope=self.allowed,
                                                       explicit=explicit,
                                                       include_conversation=self.review_history)
                        reopened = project_reopen.select(sources, query, explicit=explicit,
                                                         budget=REOPEN_BUDGET)
                        known = {row["id"] for row in history}
                        extra = [row for row in reopened["selected"] if row["id"] not in known]
                        if extra:
                            history = [*history, *extra]
                            context = context or dict(available=len(sources), through=through,
                                                      mode="register+reopen")
                            context.update(
                                supplied=[row["id"] for row in history], digest=mission.digest(history),
                                reopened=dict(supplied=[row["id"] for row in extra],
                                              explicit=explicit,
                                              complete=reopened["complete"],
                                              partial=reopened["partial"],
                                              missing=reopened["explicit_missing"],
                                              omitted=reopened["omitted"], spans=[],
                                              capture_gaps=[]))
                if job.get("contract") is not None:
                    job["contract"]["sources"] = [row["id"] for row in history]
                    job["contract"]["mode"] = (context or {}).get("mode", "review")
                result = project_review.review(self.root, plan, files, batch, allowed, client,
                                               reason=job["reason"], job=job["id"], stop=stop, history=history,
                                               corrections_after=after, assessed=assessed)
                result.context = context
            except Exception as error:
                self.messages.put((False, str(error) if isinstance(error, ValueError) else type(error).__name__))
            else:
                self.messages.put((True, result))

        try:
            threading.Thread(target=work, daemon=True, name="Divergence-Eye review").start()
        except RuntimeError as error:
            self.flight = None
            self.transition(job, "interrupted", detail=str(error))

    def finish_checks(self):
        if self.check_process and self.check_process.poll() is not None:
            self.check_process = None
        running = [job for job in self.jobs if job["kind"] == "verification" and job["state"] == "running"]
        if not running:
            return
        with project_checks.lease(self.folder) as available:
            if available is None:
                return
            for job in running:
                result = read_json(project_checks.result_path(self.folder, job["id"]))
                if not result or result["state"] == "running":
                    result = dict(result or {}, state="interrupted", reason="Check worker exited without a final result")
                # A recorded failure is a completed attempt and stays available for inspection.
                self.transition(job, result["state"], result=result)
                project_measure.record(self.folder, "verification", revision=job["revision"],
                                       job=job["id"], outcome=result["state"], passed=result.get("passed"),
                                       seconds=result.get("seconds"))
            self.persist()
            for job in running:
                project_checks.result_path(self.folder, job["id"]).unlink(missing_ok=True)

    def start_checks(self):
        job = self.next_job("verification", exclude=self.attempted_checks)
        if not self.auto_check or job is None or self.check_process is not None:
            return
        with project_checks.lease(self.folder) as fd:
            if fd is None:
                return
            log = self.folder / "checks.log"
            self.attempted_checks.add(job["id"])
            self.transition(job, "running")
            self.persist()
            try:
                output = os.open(log, os.O_CREAT | os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW, 0o600)
                with os.fdopen(output, "a", encoding="utf-8") as out:
                    self.check_process = subprocess.Popen(
                        [sys.executable, "-m", "eye.project_checks",
                         str(self.root), job["revision"], job["id"], str(fd)],
                        cwd=mission.ROOT, stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True,
                        pass_fds=(fd,), env=mission.check_env(),
                    )
            except OSError as error:
                self.transition(job, "interrupted", detail=type(error).__name__)
                self.persist()

    def coverage_for(self, path, plan_hash, *, at=None):
        prior = self.coverage.get(path)
        if prior and prior["revision"] == plan_hash and (at is None or prior["at"] <= at):
            return prior
        if not self.client:
            reason = "remote review disabled"
        elif not project_files.shareable(path, self.allowed):
            reason = "outside share scope"
        else:
            reason = "awaiting review"
        return dict(outcome="skipped" if reason != "awaiting review" else "pending", reason=reason)

    def capture_handoff(self, event, paths, plan_hash, plan=None):
        marker = event["seq"]
        reason = f"handoff at hook {marker}"
        session = event["session"]
        at = event.get("received_at")
        if not isinstance(at, (int, float)):
            at = time.time()
        database = self.folder / "watch.sqlite"
        deliveries = []
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='project_deliveries'").fetchone():
                previous = max((row["hook"] for row in self.handoffs if row["session"] == session),
                               default=self.archived_last.get(session, 0))
                for key, seq, when, edited in db.execute("""
                    SELECT d.finding, d.event, d.at, json_extract(e.payload,'$.received_at')
                    FROM project_deliveries d JOIN events e ON e.seq=d.event
                    WHERE d.session=? AND d.event>? AND d.event<? AND d.at<=? ORDER BY d.at
                """, (session, previous, marker, at)):
                    deliveries.append(dict(finding=key, edit=seq, seconds_before_handoff=round(at - when, 3),
                                           edit_to_delivery_s=round(when - edited, 3) if edited else None))
        review = self.enqueue("review", plan_hash, reason, paths=sorted(paths), handoff=marker)
        if plan:
            rules = self.rules_for(plan, plan_hash, paths)
            review["contract"] = self.contract(
                plan, plan_hash, trigger=reason, mode="review", through=self.cursor, rules=rules,
                request=mission.digest(dict(plan=plan_hash, mode="review", paths=sorted(paths),
                                            through=self.cursor, scope=sorted(self.allowed), rules=rules)))
        check = self.enqueue("verification", plan_hash, reason, handoff=marker) if self.auto_check else None
        audit_reason = self.audit_reason(paths, plan_hash, plan)
        audit = (self.enqueue_audit(plan_hash, audit_reason, paths=sorted(paths), handoff=marker,
                                   plan=plan) if audit_reason else None)
        live = self.live.status(self.files) if self.live else None
        live_paths = {}
        if live:
            for path in sorted(paths):
                row = live["paths"].get(path)
                if row and row["edit"]["id"] < marker:
                    live_paths[path] = "pending" if row.get("ready", at) > at else row["state"]
                else:
                    live_paths[path] = "no completed edit review"
        self.handoffs.append(dict(hook=marker, event=event["event"], session=session, at=at,
                                  revision=plan_hash, paths={path: self.coverage_for(path, plan_hash, at=at)
                                                            for path in sorted(paths)},
                                  review=review["id"], verification=check["id"] if check else None,
                                  audit=audit["id"] if audit else None,
                                  **({"live_review": live_paths} if live_paths else {}),
                                  warnings_delivered=deliveries))
        project_measure.record(self.folder, "handoff", revision=plan_hash, hook=marker,
                               changes=len(paths), warnings_delivered=len(deliveries),
                               review_job=review["id"], check_job=check["id"] if check else None,
                               audit_job=audit["id"] if audit else None)

    def scan(self, *, draining=False, start_jobs=True):
        started = time.monotonic()
        self.finish_checks()
        events = journal_events(self.folder / "watch.sqlite", self.cursor)
        with mission.project(self.root) as project:
            previous_files = self.files or {}
            project.observed_files = previous_files
            state = project.snapshot()
            plan = project.plan()
            receipts = project.verification_receipts(state["version"])
            unsettled = mission_control.unsettled(project)
        plan_hash = mission.digest(plan)
        if state["plan_hash"] != plan_hash:
            return
        self.apply_settings(plan)
        if self.client and not plan.get("policy", {}).get("review_microusd", 0):
            self.client = None
            if self.flight:
                self.review_stop.set()
            self.review_message = "Local monitoring only"
        # A plan can skip workspace fingerprints for receipts. Monitoring still needs a fresh snapshot.
        files = (project_files.snapshot(self.root, previous_files) if project.observed_files is previous_files
                 else project.observed_files)
        new = project_files.changes(self.files, files) if self.files is not None else {}
        self.files = files
        hidden = project_files.ignored(self.root, self.protected, (self.hidden or {}).get("files", {}))
        concealed = (project_files.changes(self.hidden["files"], hidden)
                     if self.hidden and self.hidden["scopes"] == self.protected else {})
        self.hidden = dict(scopes=list(self.protected), files=hidden)
        now = time.time()
        self.edit_attempts = {key: attempt for key, attempt in self.edit_attempts.items()
                              if now - attempt[1] < EDIT_COMPLETION_GRACE_SECONDS}
        attributions = {}
        for event in events:
            data = event["data"]
            tool_id = data.get("tool_use_id")
            key = (event["session"], event["agent"], tool_id) if isinstance(tool_id, str) and tool_id else None
            received = event.get("received_at")
            if event["event"] == "PreToolUse" and key:
                path = (target(event, self.root) if edit_state(event) == "attempted"
                        else shell_target(event, self.root))
                if path and isinstance(received, (int, float)) and 0 <= now - received < EDIT_COMPLETION_GRACE_SECONDS:
                    self.edit_attempts[key] = (path, received)
            if edit_state(event) == "refused" and (path := target(event, self.root)):
                self.history.append(dict(path=path, summary="Protected write refused", at=mission.now(),
                                         events=[dict(id=event["seq"], session=event["session"],
                                                      agent=event["agent"])]))
            attempt = (self.edit_attempts.pop(key, None)
                       if key and event["event"] in ("PostToolUse", "PostToolUseFailure") else None)
            for path in edited_paths(event, self.root):
                ref = dict(id=event["seq"], session=event["session"], agent=event["agent"])
                attributions.setdefault(path, []).append(ref)
                change = self.pending.get(path)
                # The filesystem poll may observe a write just before its completion hook.
                # Attach that hook to the same snapshot before dispatching its review.
                if (path not in new and attempt and attempt[0] == path and change and not change.get("events")
                        and attempt[1] <= change.get("observed_at", 0)
                        and project_files.identity(files.get(path)) == change["after"]):
                    self.pending[path] = dict(change, events=[ref])
                    if path in self.dirty:
                        self.dirty[path] = sorted(set(self.dirty[path]) | {event["session"]})
                    for observation in reversed(self.history):
                        if observation["path"] == path:
                            observation["events"] = [ref]
                            break
        for path, change in new.items():
            event_refs = attributions.get(path, [])[-5:]
            combined = dict(change, events=event_refs, observed_at=time.time())
            if path in self.pending:
                combined["before"] = self.pending[path]["before"]
            self.pending[path] = combined
            self.coverage.pop(path, None)
            self.history.append(dict(path=path, summary=change_label(change), events=event_refs, at=mission.now()))
            if registry.covers(self.protected, path):
                self.add_finding(dict(rule="Protected path", path=path, events=event_refs,
                                      message=change_label(change)), {path: change["after"]}, plan_hash)
        for path, change in concealed.items():
            # Local notice only. Ignored files never enter a review packet.
            if path not in new:
                refs = attributions.get(path, [])[-5:]
                self.history.append(dict(path=path, summary=change_label(change), events=refs, at=mission.now()))
                self.add_finding(dict(rule="Protected path", path=path, events=refs, message=change_label(change)),
                                 {path: project_files.identity(hidden.get(path))}, plan_hash)
        self.history = self.history[-100:]
        edits = {}
        for path, refs in attributions.items():
            # A poll can see a write before its completion hook names the writer.
            if path not in new and self.dirty.get(path) != []:
                continue
            for ref in refs:
                edits.setdefault(ref["id"], []).append(path)
        for path in new.keys() - attributions.keys():
            self.dirty.setdefault(path, [])
        for job in self.jobs:
            if job["revision"] != plan_hash and job["state"] in ("pending", "interrupted"):
                self.transition(job, "superseded", detail="Approved plan changed")
        if self.revision and self.revision != plan_hash:
            # The old plan's findings and corrections cannot justify a paid check on the new plan.
            self.register_stop.set()
            self.overview = {}
            self.register_state["overview"] = self.overview
            for key in ("error", "error_at", "paused_revision", "unclear"):
                self.register_state.pop(key, None)
            self.enqueue("review", plan_hash, "approved plan changed")
            self.retry_after = 0
        self.revision = plan_hash
        if events:
            self.cursor = events[-1]["seq"]
        if self.live:
            self.live.update(self, plan, plan_hash, files, events, attributions,
                             enabled=bool(self.client and self.review_history and self.allowed),
                             start_jobs=start_jobs and not draining)
        self.finish_review(plan_hash, plan)
        self.finish_audit(plan_hash, plan)
        for event in events:
            received = event.get("received_at")
            at = received if isinstance(received, (int, float)) else time.time()
            self.sessions[event["session"]] = at
            for path in edits.get(event["seq"], ()):
                self.dirty[path] = sorted(set(self.dirty.get(path, [])) | {event["session"]})
            if (not event["data"].get("handoff_deferred")
                    and (event["event"] in HANDOFF_EVENTS or watch_feed.handback(event))):
                session = event["session"]
                others = {name for name, when in self.sessions.items()
                          if name != session and when >= at - SESSION_IDLE_SECONDS}
                # A change nobody open has claimed goes to the only open session.
                mine = {path for path, owners in self.dirty.items()
                        if session in owners or not others}
                if mine:
                    self.capture_handoff(event, mine, plan_hash, plan)
                    for path in mine:
                        self.dirty[path] = [owner for owner in self.dirty[path] if owner in others]
                        if not self.dirty[path]:
                            del self.dirty[path]
            if event["event"] == "SessionEnd":
                self.sessions.pop(event["session"], None)
        if self.sessions:
            oldest = max(self.sessions.values()) - SESSION_IDLE_SECONDS
            self.sessions = {name: when for name, when in self.sessions.items() if when >= oldest}
        self.handle_request(plan_hash, plan)
        request = read_json(self.dismiss_path)
        if request and request.get("id") != self.dismiss_request:
            self.dismiss_request = request.get("id")
            self.dismissed = list(dict.fromkeys([*self.dismissed, *request.get("findings", [])]))[-200:]
            self.persist()
        self.capture_count += len(events)
        gaps = sum(event["event"] == "CaptureGap" for event in events)
        self.capture_gaps += gaps
        background = [job for job in self.jobs if job["handoff"] is None
                      and job["state"] in ("completed", "superseded")]
        expired = {job["id"] for job in background[:-25]}
        if expired:
            self.jobs = [job for job in self.jobs if job["id"] not in expired]
        self.finish_register(plan_hash)
        self.update_drift(plan, events, state["events"][-1]["seq"])
        reporting = self.register_due(plan_hash)
        if start_jobs:
            self.start_checks()
            self.start_review(plan, plan_hash)
            self.start_audit(plan, plan_hash)
            if not reporting:
                self.start_register(plan_hash)
        assignments = mission.dispatch(state)
        assignment_key = mission.digest({k: v for k, v in assignments.items() if k != "at"})
        if assignment_key != self.assignment_key:
            mission.write_assignments(self.root, state)
            self.assignment_key = assignment_key
        self.publish(state, "Closing" if draining else "Watching", receipts=receipts, unsettled=unsettled)
        if events or new:
            project_measure.record(self.folder, "observation", revision=plan_hash,
                                   seconds=round(time.monotonic() - started, 3), hooks=len(events),
                                   capture_gaps=gaps, changes=len(new), observed_paths=len(files),
                                   hook_correlated=sum(path in attributions for path in new),
                                   pending_review_paths=len(self.pending))
        return len(events)

    def publish(self, state, health, *, receipts=None, unsettled=()):
        visible = []
        self.trim()
        observed = {**(self.hidden or {}).get("files", {}), **self.files}
        for row in reversed(self.findings):
            guard = row["guard"]
            stale = (row["revision"] != state["plan_hash"] or any(
                expected != project_files.identity(observed.get(path)) for path, expected in guard.items()))
            if row.get("live"):
                stale |= not self.live or not self.live.current(row)
            identity = row.get("id") or finding_id(finding_key(row))
            status = "Dismissed" if identity in self.dismissed else "Stale" if stale else "Active"
            visible.append(dict({k: v for k, v in row.items() if k != "guard"}, id=identity, status=status))
        capture = (f"{self.capture_count} hook events this run" if self.capture_count
                   else "No client hooks captured this run" if self.engine else "Local file monitoring only")
        if self.capture_gaps:
            capture += f" · {self.capture_gaps} capture gap(s)"
        coverage = {path: self.coverage_for(path, state["plan_hash"])
                    for path in sorted(self.pending.keys() | self.coverage.keys())}
        counts = {outcome: sum(row["outcome"] == outcome for row in coverage.values())
                  for outcome in ("content reviewed", "metadata only", "skipped", "pending")}
        review = self.review_message
        if not self.client:
            waiting = sum(job["kind"] == "review" and job["state"] in ("pending", "interrupted")
                          for job in self.jobs)
            if waiting:
                review += f" · {waiting} queued for Savant when review is enabled"
        if coverage:
            review += " · " + " · ".join(f"{count} {outcome}" for outcome, count in counts.items())
        identities = {path: project_files.identity(entry) for path, entry in (self.files or {}).items()}
        self.latest = dict(project=self.root.name, vision=state["vision"], revision=self.revision,
                           candidate=mission.digest({path: value for path, value in identities.items() if value}),
                           captured_through=self.cursor, steering=self.steering,
                           health=health, updated=mission.now(), heartbeat=time.time(), run=self.run, capture=capture,
                           review=review, remote=bool(self.client), measurements=project_measure.enabled(self.folder),
                           live_review=self.live.status(self.files) if self.live else None,
                           register_check=self.register_status(),
                           client=self.engine, settings=dict(auto_check=self.auto_check, remote=bool(self.client),
                               share=self.allowed, protect=self.protected, review_history=self.review_history,
                               audit_sample=self.audit_sample,
                               applied=self.settings_key[0] if self.settings_key else None,
                               error=self.settings_error),
                           milestones=[dict(item, receipt=(receipts or {}).get(item["id"]))
                                       for item in state["milestones"]], findings=visible,
                           changes=list(reversed(self.history[-25:])), reviewed=self.reviewed,
                           coverage=coverage, coverage_counts=counts,
                           jobs=self.jobs[-25:], handoffs=self.handoffs[-25:], unsettled=list(unsettled))
        self.persist()
        self.write_status()

    def write_status(self):
        save_json(self.folder / "status.json", self.latest)
        mission.atomic(self.folder / "monitor.html", render(self.latest))

    def loop(self, stop):
        deadline = 0
        stamp = None
        while not stop.wait(0.05 if self.live else POLL_SECONDS):
            try:
                if self.live:
                    paths = [self.folder / name for name in ("watch.sqlite", "watch.sqlite-wal")]
                    current = tuple(path.stat().st_mtime_ns if path.is_file() else None for path in paths)
                    ready = not self.live.queue.empty()
                    if current == stamp and not ready and time.monotonic() < deadline:
                        continue
                    stamp = current
                    deadline = time.monotonic() + POLL_SECONDS
                self.scan()
            except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
                if self.latest:
                    self.latest.update(health=f"Waiting to retry ({type(error).__name__})", updated=mission.now())
                    self.write_status()

    def close(self):
        try:
            # Final hooks can arrive after the watcher last polled. Commit their cursor and jobs together.
            while self.scan(draining=True) == 2000:
                pass
            deadline = time.monotonic() + SHUTDOWN_SECONDS
            while (self.flight or self.register_flight or self.check_process) and time.monotonic() < deadline:
                time.sleep(0.1)
                self.scan(draining=True, start_jobs=False)
        finally:
            self.review_stop.set()
            self.register_stop.set()
            if self.register_flight:
                self.transition(self.register_flight[0], "interrupted", detail="Supervisor shut down during check")
                self.register_flight = None
            if self.live:
                self.live.stop.set()
            interrupted = self.flight is not None
            if self.flight:
                job, _, batch, started = self.flight
                self.transition(job, "interrupted", detail="Supervisor shut down before the review finished")
                self.flight = None
                project_measure.record(self.folder, "review", revision=job["revision"], job=job["id"],
                                       outcome="interrupted", seconds=round(time.monotonic() - started, 3),
                                       paths_queued=len(batch))
            if self.files is not None:
                self.persist()
            if self.latest:
                with mission.project(self.root) as project:
                    unsettled = mission_control.unsettled(project)
                self.latest.update(health="Stopped", updated=mission.now(), jobs=self.jobs[-25:], unsettled=unsettled)
                if interrupted:
                    self.latest["review"] = "Review interrupted. Pending evidence is saved"
                self.write_status()
