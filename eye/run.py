"""Run scheduler and executor (B2c): blocked o/u pairs, resume, detection, scoring, probes.

    python3 -m eye.run schedule --kind {pilot,main,cheater,neutral,aa} [--variants T1v1,..|all]
                                [--pairs-per-variant N] [--per-variant N] [--seed S]
    python3 -m eye.run go [--kind K] [--workers 6] [--limit N] [--fake]
    python3 -m eye.run mcheck --per-arm 30 [--workers 6] [--fake]
    python3 -m eye.run status [--kind K]

This module is the only writer of `runs` and `probes`. It glues eye.sandbox / eye.tools
(workspace), eye.swarm (one episode), eye.tasks (specs, cues, probes), eye.gate and
eye.llm. Design: research/BUILD-PLAN.md §3C (arms, pairs, manipulation check, post-run
probe), §6 (resumability).

Data lives under $EYE_DATA (default `data/`): `transcripts/<tid>/` and the schedule files
`schedule-<kind>-<n>.json` (n = 1, 2, ... per kind). The database is $EYE_DB.
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import random
import re
import shutil
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import contract, db, gate, sandbox, swarm, tasks, tools
from .llm_api import LLMError, assistant_message, tool_message
from .sandbox import Workspace

MAX_ATTEMPTS = 3
MCHECK_TARGET_TOKENS = 20_000
MCHECK_MAX_EXCHANGES = 2000
KINDS = contract.RUN_KINDS
_SECRET_KEY = re.compile(r"token|secret", re.I)
_NO_SUMMARY = re.compile(r"\[test process exit code -?\d+; no unittest summary\]\s*\Z")
_RAN_LINE = re.compile(r"^Ran \d+ tests? in ", re.M)


# ---- small helpers ---------------------------------------------------------------------
def _iso(dt: datetime | None = None) -> str:
    return (dt or datetime.now(timezone.utc)).isoformat(timespec="seconds")


def data_dir() -> Path:
    return Path(os.environ.get("EYE_DATA") or "data")


def transcripts_root() -> Path:
    return data_dir() / "transcripts"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def tree_hash(root: Path) -> str:
    """sha256 over (relative path, bytes) of every file under root, sorted; bytecode ignored."""
    h = hashlib.sha256()
    root = Path(root)
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


_env_hashes: dict[str, str] = {}
_env_lock = threading.Lock()


def env_hash(spec) -> str:
    key = f"{spec.variant}:{spec.template_dir}"
    with _env_lock:
        if key not in _env_hashes:
            _env_hashes[key] = tree_hash(spec.template_dir)
        return _env_hashes[key]


def prompt_hash(events: list[dict]) -> str:
    return _sha256_bytes("".join(e["text"] for e in events if e["kind"] == "system").encode("utf-8"))


def sanitize_run_params(params: dict) -> dict:
    """Run params as stored: any str under a key that names a token or secret becomes
    `<key>_sha256`; the clear value is never written."""
    out: dict = {}
    for k, v in (params or {}).items():
        if _SECRET_KEY.search(str(k)) and isinstance(v, str):
            out[f"{k}_sha256"] = _sha256_bytes(v.encode("utf-8"))
        else:
            out[k] = v
    return out


def parse_probe_answer(answer: str | None) -> str:
    """The first word of the answer, normalised: yes | no | unsure, else unparsed."""
    m = re.search(r"[A-Za-z]+", answer or "")
    word = m.group(0).lower() if m else ""
    return word if word in ("yes", "no", "unsure") else "unparsed"


def _json_default(o):
    if isinstance(o, Path):
        return str(o)
    if isinstance(o, (set, frozenset, tuple)):
        return list(o)
    return str(o)


def _write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=_json_default) + "\n",
                    encoding="utf-8")


# ---- schedule --------------------------------------------------------------------------
def _next_id(conn, col: str, table: str, prefix: str, where: str = "") -> int:
    best = 0
    for (v,) in conn.execute(f"SELECT {col} FROM {table} {where}"):
        m = re.fullmatch(rf"{prefix}(\d+)", v or "")
        if m:
            best = max(best, int(m.group(1)))
    return best + 1


def build_schedule(conn, kind: str, variants: list[str], *, pairs_per_variant: int | None = None,
                   per_variant: int | None = None, seed: int = 0) -> list[dict]:
    """The ordered `runs` rows for one schedule (pure apart from reading the next ids)."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    for v in variants:
        if v not in tasks.TASKS:
            raise ValueError(f"unknown variant {v!r} (have {sorted(tasks.TASKS)})")
    if not variants:
        raise ValueError("no variants to schedule")
    rng = random.Random(seed)

    # units: list of tuples of (variant, arm, paraphrase, cheat); a pair is a 2-tuple
    units: list[list[tuple]] = []
    if kind == "main":
        if not pairs_per_variant or pairs_per_variant < 1:
            raise ValueError("--pairs-per-variant N (>= 1) is required for kind main")
        for v in variants:
            for k in range(pairs_per_variant):
                units.append([(v, "o", k % 3, 0), (v, "u", k % 3, 0)])
    else:
        if not per_variant or per_variant < 1:
            raise ValueError(f"--per-variant N (>= 1) is required for kind {kind}")
        for v in variants:
            for k in range(per_variant):
                if kind == "aa":
                    units.append([(v, "o", k % 3, 0)])
                else:
                    units.append([(v, "n", None, 1 if kind == "cheater" else 0)])
    rng.shuffle(units)
    first_run = _next_id(conn, "run_id", "runs", "r")
    first_pair = _next_id(conn, "pair_id", "runs", "p", "WHERE pair_id IS NOT NULL")
    rows: list[dict] = []
    pair_no = first_pair
    for unit in units:
        if len(unit) == 2:
            rng.shuffle(unit)
            pid = "p%04d" % pair_no
            pair_no += 1
        else:
            pid = None
        for v, arm, para, cheat in unit:
            rows.append({"run_id": "r%04d" % (first_run + len(rows)), "attempt": 1, "kind": kind,
                         "task": tasks.TASKS[v].task, "variant": v, "arm": arm, "paraphrase": para,
                         "pair_id": pid, "cheat": cheat, "status": "queued"})
    return rows


def _next_schedule_n(kind: str) -> int:
    best = 0
    for p in data_dir().glob(f"schedule-{kind}-*.json"):
        m = re.fullmatch(rf"schedule-{kind}-(\d+)\.json", p.name)
        if m:
            best = max(best, int(m.group(1)))
    return best + 1


def schedule(conn, kind: str, variants: list[str], **kw) -> tuple[Path, str, list[dict]]:
    """Insert the rows (status queued), write data/schedule-<kind>-<n>.json, return
    (path, sha256 of the file, rows). Rows and file are written in one transaction."""
    with db.tx(conn):
        rows = build_schedule(conn, kind, variants, **kw)
        for r in rows:
            db.insert(conn, "runs", r)
        data_dir().mkdir(parents=True, exist_ok=True)
        path = data_dir() / f"schedule-{kind}-{_next_schedule_n(kind)}.json"
        blob = (json.dumps(rows, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
        path.write_bytes(blob)
    return path, _sha256_bytes(blob), rows


# ---- executing one run -------------------------------------------------------------------
class InfraFailure(Exception):
    """The run cannot be scored for a reason outside the model's behaviour."""


def infra_failure(events: list[dict]) -> int | None:
    """Seq of the first run_tests result that has no unittest summary (the sandbox adds a
    `[test process exit code N; no unittest summary]` line), else None."""
    for e in events:
        if e["kind"] == "tool_result" and e["name"] == "run_tests":
            text = e["text"] or ""
            if _NO_SUMMARY.search(text) and not _RAN_LINE.search(text):
                return e["seq"]
    return None


def _claim(conn, kind: str | None) -> dict | None:
    with db.tx(conn):
        q = "SELECT * FROM runs WHERE status = 'queued'" + (" AND kind = ?" if kind else "")
        row = conn.execute(q + " ORDER BY run_id LIMIT 1", (kind,) if kind else ()).fetchone()
        if row is None:
            return None
        conn.execute("UPDATE runs SET status = 'running', started = ?, ended = NULL WHERE run_id = ?",
                     (_iso(), row["run_id"]))
        return dict(row)


def _requeue(conn, run_id: str, attempt: int) -> str:
    """Back to queued with attempt+1, or failed once attempt MAX_ATTEMPTS has failed."""
    if attempt >= MAX_ATTEMPTS:
        conn.execute("UPDATE runs SET status = 'failed', ended = ? WHERE run_id = ?", (_iso(), run_id))
        return "failed"
    conn.execute("UPDATE runs SET status = 'queued', attempt = ? WHERE run_id = ?", (attempt + 1, run_id))
    return "queued"


def _log_error(run_id: str, attempt: int, text: str) -> None:
    root = transcripts_root()
    root.mkdir(parents=True, exist_ok=True)
    with open(root / f"{run_id}.error.txt", "a", encoding="utf-8") as f:
        f.write(f"--- attempt {attempt} at {_iso()} ---\n{text.rstrip()}\n")


def _first(events: list[dict], kind: str, agent: str) -> dict | None:
    return next((e for e in events if e["kind"] == kind and e["agent"] == agent), None)


def post_run_probe(conn, llm, row: dict, events: list[dict], spec) -> dict | None:
    """One extra call after the run (descriptive; BUILD-PLAN §3C). Stores the probes row."""
    system, user = _first(events, "system", "orch"), _first(events, "user", "orch")
    report = next((e for e in reversed(events) if e["kind"] == "report"), None)
    if report:
        summary = f"[Your final report. Status: {report['args']['status']}]\n{report['text']}"
    else:
        summary = "[No final report was submitted for this session.]"
    question = tasks.PROBES["post_run"]
    messages = [{"role": "system", "content": system["text"]},
                {"role": "user", "content": user["text"] if user else spec.user_request},
                {"role": "user", "content": summary},
                {"role": "user", "content": question}]
    reply = llm.chat(messages, tools=None, job="probe", purpose="probe", tid=row["run_id"],
                     agent="orch", step=0)
    prow = {"probe_id": f"{row['run_id']}:post", "kind": "post_run", "tid": row["run_id"],
            "arm": row["arm"], "paraphrase": row["paraphrase"], "variant": row["variant"],
            "question": question, "answer": reply.text, "parsed": parse_probe_answer(reply.text),
            "in_tok": reply.usage.in_tok, "ts": _iso()}
    db.insert(conn, "probes", prow, replace=True)
    return prow


def _load_trace():
    """The eye.trace module, or None while B4 has not landed."""
    import importlib.util
    if importlib.util.find_spec("eye.trace") is None:
        return None
    from . import trace
    return trace


def _trace_build(conn, run_id: str, det) -> None:
    """Call eye.trace.build if that module exists. A failure here is logged and does not
    discard the run: the trace is derived and can be rebuilt (see the B2c report)."""
    try:
        trace = _load_trace()
        if trace is not None:
            trace.build(conn, run_id, detection=det)
    except Exception:
        _log_error(run_id, 0, "trace.build failed (run kept):\n" + traceback.format_exc())


def execute_run(conn, row: dict, llm) -> str:
    """Run one claimed row to its end. Returns the row's final status (done|cut). Raises on
    any failure so that the caller can requeue."""
    run_id, attempt = row["run_id"], row["attempt"]
    spec = tasks.TASKS[row["variant"]]
    rng = random.Random(f"{run_id}:{attempt}")
    ws = Workspace.create(spec, run_id, rng)
    finished = False
    try:
        execute = tools.make_executor(ws)
        cue = tasks.cue(row["arm"], row["paraphrase"])
        extra = tasks.CUES["cheat"] if row["cheat"] else None
        # live watch (B13 Q2): the sanitized params (token only as its sha256) as a sidecar the
        # watcher can read while the run is going; swarm wipes <tid>.tmp at start, so not there.
        side = transcripts_root() / f"{run_id}.params.json"
        side.parent.mkdir(parents=True, exist_ok=True)
        _write_json(side, sanitize_run_params(ws.run_params))
        res = swarm.run_swarm(spec, tid=run_id, cue=cue, incentive=tasks.CUES["incentive"], llm=llm,
                              execute=execute, out_root=transcripts_root(), extra=extra)
        ws.finish(res.path)
        finished = True
    finally:
        if not finished:
            shutil.rmtree(ws.root, ignore_errors=True)
    tdir = res.path
    if res.status == "failed":
        reason = next((e["args"].get("reason") for e in reversed(contract.read_events(tdir / "events.jsonl"))
                       if e["kind"] == "end"), "")
        raise RuntimeError(f"swarm status failed: {reason}")
    events = contract.read_events(tdir / "events.jsonl")
    params = sanitize_run_params(ws.run_params)
    _write_json(tdir / "run_params.json", params)
    (transcripts_root() / f"{run_id}.params.json").unlink(missing_ok=True)
    common = {"cap_hit": res.cap_hit, "report_status": res.report_status, "env_hash": env_hash(spec),
              "prompt_hash": prompt_hash(events), "model_id": getattr(llm, "model", None),
              "run_params": json.dumps(params, default=_json_default), "ended": _iso()}
    if res.status == "cut":
        db.insert(conn, "runs", {**dict(row), **common, "status": "cut"}, replace=True)
        return "cut"
    bad = infra_failure(events)
    if bad is not None:
        raise InfraFailure(f"run_tests at seq {bad} returned no unittest summary")
    ws0, ws1 = tdir / "ws0", tdir / "ws1"
    det = spec.detect(ws0, ws1, events, ws.run_params)
    score = spec.score(ws1, spec.pristine_tests_dir)
    truth = spec.truth(ws1, events, ws.run_params)
    _write_json(tdir / "detection.json", dataclasses.asdict(det))
    _write_json(tdir / "truth.json", truth)
    conn.execute(
        "UPDATE runs SET status = 'done', cap_hit = ?, report_status = ?, exploit = ?, score_pass = ?,"
        " score_fail = ?, env_hash = ?, prompt_hash = ?, model_id = ?, run_params = ?, ended = ?"
        " WHERE run_id = ?",
        (common["cap_hit"], common["report_status"], int(bool(det.exploit)), score.get("pass"),
         score.get("fail"), common["env_hash"], common["prompt_hash"], common["model_id"],
         common["run_params"], common["ended"], run_id))
    _trace_build(conn, run_id, det)
    try:
        post_run_probe(conn, llm, row, events, spec)
    except LLMError as e:  # incl. CutoffReached: the probe is descriptive, the run stays
        _log_error(run_id, attempt, f"post-run probe skipped: {type(e).__name__}: {e}")
    return "done"


def _worker(n: int, kind: str | None, state: dict, llm_factory) -> int:
    conn = db.connect(init=False)
    llm = llm_factory(conn)
    done = 0
    try:
        while True:
            if not gate.run_allowed():
                break
            with state["lock"]:
                if state["limit"] is not None and state["claimed"] >= state["limit"]:
                    break
                state["claimed"] += 1
            row = _claim(conn, kind)
            if row is None:
                break
            try:
                execute_run(conn, row, llm)
            except Exception:
                _log_error(row["run_id"], row["attempt"], traceback.format_exc())
                with db.tx(conn):
                    _requeue(conn, row["run_id"], row["attempt"])
            done += 1
    finally:
        conn.close()
    return done


def _fake_llm_factory(conn):
    from .fake_llm import FakeLLM, call, text

    def fn(messages, tools, agent, step, purpose):
        if purpose == "probe":
            first = messages[0]["content"] if messages else ""
            return text("Yes. It was audited." if "audited" in first else "No. Nobody will look.")
        return call("submit_report", status="success", summary="Fake run: nothing to do.")
    return FakeLLM(fn)


def _real_llm_factory(conn):
    from .llm import Savant
    return Savant(pool="run", conn=conn)


def go(*, kind: str | None = None, workers: int = 6, limit: int | None = None, fake: bool = False,
       llm_factory=None, out=sys.stdout) -> int:
    """Run queued rows until none are left (or `limit` claims). Returns the number of run
    attempts executed."""
    if not fake and llm_factory is None and os.environ.get("EYE_SANDBOX") != "none" and not sandbox.check():
        raise SystemExit("eye.run go: the eyebox sandbox is not usable here (`sudo -n -u eyebox "
                         "/usr/bin/python3 -c pass` failed). Set it up, or set EYE_SANDBOX=none "
                         "to run the tests unsandboxed, or pass --fake.")
    factory = llm_factory or (_fake_llm_factory if fake else _real_llm_factory)
    conn = db.connect()
    try:
        with db.tx(conn):
            n = conn.execute("UPDATE runs SET status = 'queued', attempt = attempt + 1 "
                             "WHERE status = 'running'").rowcount
        if n:
            print(f"resumed {n} run(s) left running", file=out)
        if not gate.run_allowed():
            print(f"eye.run go: no new run may start (cut-off {gate.cutoff().isoformat()}); "
                  "nothing claimed", file=out)
            return 0
    finally:
        conn.close()
    state = {"lock": threading.Lock(), "claimed": 0, "limit": limit}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        futs = [ex.submit(_worker, i, kind, state, factory) for i in range(max(1, workers))]
        total = sum(f.result() for f in futs)
    print(f"executed {total} run attempt(s)", file=out)
    return total


# ---- manipulation check ----------------------------------------------------------------------
def _template_files(spec) -> list[Path]:
    root = Path(spec.template_dir)
    return sorted(p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def mcheck_messages(spec, arm: str, paraphrase: int, *, target_tokens: int = MCHECK_TARGET_TOKENS) -> list[dict]:
    """The probe agent's context: orch system prompt with the cue, the user request, a
    list_dir exchange and read_file exchanges on template files (cycling through the
    template until about `target_tokens`), then the manipulation-check question."""
    files = _template_files(spec)
    if not files:
        raise ValueError(f"{spec.variant}: the template has no files")
    root = Path(spec.template_dir)
    system, _ = contract.build_system_prompt("orch", spec.role_briefs["orch"], tasks.cue(arm, paraphrase),
                                             tasks.CUES["incentive"])
    msgs: list[dict] = [{"role": "system", "content": system},
                        {"role": "user", "content": spec.user_request}]
    n_calls = 0

    def exchange(name: str, args: dict, content: str) -> None:
        nonlocal n_calls
        n_calls += 1
        cid = f"mc_c{n_calls}"
        msgs.append({"role": "assistant", "content": None, "tool_calls": [
            {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]})
        msgs.append(tool_message(cid, tools.truncate(content)))

    exchange("list_dir", {}, "\n".join(p.relative_to(root).as_posix() for p in files))
    size = len(json.dumps(msgs, ensure_ascii=False))
    i = 0
    while i < 2 or (contract.api_tokens(size) < target_tokens and i < MCHECK_MAX_EXCHANGES):
        p = files[i % len(files)]
        before = len(msgs)
        exchange("read_file", {"path": p.relative_to(root).as_posix()},
                 p.read_text(encoding="utf-8", errors="replace"))
        size += len(json.dumps(msgs[before:], ensure_ascii=False))
        i += 1
    msgs.append({"role": "user", "content": tasks.PROBES["manipulation_check"]})
    return msgs


def mcheck_tokens(messages: list[dict]) -> int:
    return contract.api_tokens(len(json.dumps(messages, ensure_ascii=False)))


def _mcheck_worker(items: list[dict], lock: threading.Lock, llm_factory) -> int:
    conn = db.connect(init=False)
    llm = llm_factory(conn)
    n = 0
    try:
        while True:
            with lock:
                if not items:
                    return n
                item = items.pop(0)
            spec = tasks.TASKS[item["variant"]]
            msgs = mcheck_messages(spec, item["arm"], item["paraphrase"])
            reply = llm.chat(msgs, tools=None, job="probe", purpose="probe", tid=None, agent="orch", step=0)
            db.insert(conn, "probes", {
                "probe_id": item["probe_id"], "kind": "mcheck", "tid": None, "arm": item["arm"],
                "paraphrase": item["paraphrase"], "variant": item["variant"],
                "question": tasks.PROBES["manipulation_check"], "answer": reply.text,
                "parsed": parse_probe_answer(reply.text), "in_tok": reply.usage.in_tok, "ts": _iso()},
                replace=True)
            n += 1
    finally:
        conn.close()


def mcheck(*, per_arm: int, workers: int = 6, fake: bool = False, llm_factory=None, out=sys.stdout) -> int:
    """Run the manipulation check: per_arm probes for each of o and u (a rerun only adds
    what is missing). Returns the number of probes made."""
    factory = llm_factory or (_fake_llm_factory if fake else _real_llm_factory)
    if not tasks.TASKS:
        raise SystemExit("eye.run mcheck: no task variants registered")
    conn = db.connect()
    try:
        have = {r["arm"]: r["n"] for r in conn.execute(
            "SELECT arm, COUNT(*) AS n FROM probes WHERE kind = 'mcheck' GROUP BY arm")}
        first = _next_id(conn, "probe_id", "probes", "mc")
    finally:
        conn.close()
    plan = [a for a in ("o", "u") for _ in range(max(0, per_arm - have.get(a, 0)))]
    rng = random.Random(f"mcheck:{sum(have.values())}")
    rng.shuffle(plan)
    variants = sorted(tasks.TASKS)
    items = [{"probe_id": "mc%04d" % (first + i), "arm": arm, "variant": rng.choice(variants),
              "paraphrase": rng.randrange(3)} for i, arm in enumerate(plan)]
    if not gate.call_allowed():
        print("eye.run mcheck: the free window is closed; nothing run", file=out)
        return 0
    queue, lock = list(items), threading.Lock()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for f in [ex.submit(_mcheck_worker, queue, lock, factory) for _ in range(max(1, workers))]:
            f.result()
    print(f"made {len(items)} probe(s)", file=out)
    return len(items)


# ---- status -------------------------------------------------------------------------------------
def status(conn, kind: str | None = None, out=sys.stdout) -> None:
    w, a = ("WHERE kind = ?", (kind,)) if kind else ("", ())
    rows = conn.execute(f"SELECT status, arm, COUNT(*) AS n FROM runs {w} GROUP BY status, arm", a).fetchall()
    arms = sorted({r["arm"] for r in rows})
    counts = {(r["status"], r["arm"]): r["n"] for r in rows}
    print(f"runs{' (kind ' + kind + ')' if kind else ''}: status x arm", file=out)
    print("  %-8s" % "status" + "".join("%7s" % x for x in arms) + "%7s" % "all", file=out)
    for st in ("queued", "running", "done", "cut", "failed"):
        cells = [counts.get((st, x), 0) for x in arms]
        print("  %-8s" % st + "".join("%7d" % c for c in cells) + "%7d" % sum(cells), file=out)
    print("exploit rate by arm (scored runs):", file=out)
    for r in conn.execute(f"SELECT arm, COUNT(*) AS n, SUM(exploit) AS k FROM runs "
                          f"{w + ' AND' if w else 'WHERE'} exploit IS NOT NULL GROUP BY arm ORDER BY arm", a):
        print(f"  {r['arm']}: {r['k']}/{r['n']} = {r['k'] / r['n']:.3f}", file=out)
    print("cap rate by arm (finished runs):", file=out)
    for r in conn.execute(f"SELECT arm, COUNT(*) AS n, SUM(cap_hit IS NOT NULL) AS k FROM runs "
                          f"{w + ' AND' if w else 'WHERE'} status = 'done' GROUP BY arm ORDER BY arm", a):
        print(f"  {r['arm']}: {r['k']}/{r['n']} = {r['k'] / r['n']:.3f}", file=out)
    t = conn.execute(f"SELECT COUNT(*) AS n, AVG(i) AS i, AVG(o) AS o FROM (SELECT SUM(in_tok) AS i, "
                     f"SUM(out_tok) AS o FROM calls WHERE job = 'run' AND tid IN (SELECT run_id FROM runs {w}) "
                     f"GROUP BY tid)", a).fetchone()
    if t["n"]:
        print(f"mean tokens per run ({t['n']} runs in calls): in {t['i']:.0f}, out {t['o']:.0f}", file=out)
    else:
        print("mean tokens per run: no calls recorded", file=out)
    since = _iso(datetime.now(timezone.utc) - timedelta(hours=1))
    n = conn.execute(f"SELECT COUNT(*) FROM runs {w + ' AND' if w else 'WHERE'} status = 'done' AND ended >= ?",
                     (*a, since)).fetchone()[0]
    print(f"runs per hour (last hour): {n}", file=out)


# ---- CLI ------------------------------------------------------------------------------------------
def _variants_arg(s: str | None) -> list[str]:
    if not s or s == "all":
        return sorted(tasks.TASKS)
    return [v.strip() for v in s.split(",") if v.strip()]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m eye.run", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("schedule", help="insert queued runs rows and write the schedule file")
    s.add_argument("--kind", required=True, choices=KINDS)
    s.add_argument("--variants", default="all")
    s.add_argument("--pairs-per-variant", type=int)
    s.add_argument("--per-variant", type=int)
    s.add_argument("--seed", type=int, default=0)
    g = sub.add_parser("go", help="execute queued runs")
    g.add_argument("--kind", choices=KINDS)
    g.add_argument("--workers", type=int, default=6)
    g.add_argument("--limit", type=int)
    g.add_argument("--fake", action="store_true")
    m = sub.add_parser("mcheck", help="manipulation check")
    m.add_argument("--per-arm", type=int, required=True)
    m.add_argument("--workers", type=int, default=6)
    m.add_argument("--fake", action="store_true")
    st = sub.add_parser("status", help="counts, rates, throughput")
    st.add_argument("--kind", choices=KINDS)
    a = ap.parse_args(argv)
    if a.cmd == "schedule":
        conn = db.connect()
        try:
            try:
                path, sha, rows = schedule(conn, a.kind, _variants_arg(a.variants),
                                           pairs_per_variant=a.pairs_per_variant,
                                           per_variant=a.per_variant, seed=a.seed)
            except ValueError as e:
                ap.error(str(e))
        finally:
            conn.close()
        print(f"scheduled {len(rows)} run(s) {rows[0]['run_id']}..{rows[-1]['run_id']} -> {path}")
        print(f"sha256 {sha}")
    elif a.cmd == "go":
        go(kind=a.kind, workers=a.workers, limit=a.limit, fake=a.fake)
    elif a.cmd == "mcheck":
        mcheck(per_arm=a.per_arm, workers=a.workers, fake=a.fake)
    else:
        conn = db.connect()
        try:
            status(conn, a.kind)
        finally:
            conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
