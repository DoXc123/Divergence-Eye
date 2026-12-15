"""The real Savant client (H1, laptop only: it reads ~/.config/subq/key in-process).

Limits are enforced ACROSS processes, because runs, the reader and the canaries run as
separate background jobs:
- **Slots:** 10 flock files `$EYE_LOCKS/slot<i>.lock` (default db/locks). Pool "run" uses
  slots 0–6, pool "read" 7–9 ("any" uses all 10). A request with est_in ≥ 500k also
  takes one of 2 `big<i>.lock` files.
- **TPM:** a 60 s window in the SQLite `tpm` table; a request waits until
  window + est_in ≤ 4.5M.
- **Backoff:** a 429 sets `kv.backoff_until` and every process waits it out.
- **Gate:** eye.gate.check_call() before every attempt (no call after the cut-off).
- **Ledger:** every completed call → `calls` row (job, tid, agent, step, purpose, tokens, ms).
"""
from __future__ import annotations

import fcntl
import http.client
import json
import os
import sqlite3
import random
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import db, gate
from .contract import api_tokens
from .llm_api import LLMError, RateLimited, Reply, parse_sse

API = "https://api.subq.ai/v1/chat/completions"
MODEL = "subq-savant-1.4"
TPM_LIMIT = 4_500_000
BIG_IN = int(os.environ.get("EYE_BIG_IN", "500000"))  # context ladder raises it for 500k windows
RUN_SLOTS = int(os.environ.get("EYE_RUN_SLOTS", "7"))  # supervision loop: 8 (8 chains + 2 reads = Savant's 10)
POOLS = {"run": range(0, RUN_SLOTS), "read": range(RUN_SLOTS, 10), "any": range(0, 10)}
N_BIG = 2
MAX_ATTEMPTS = 6


def _locks_dir() -> Path:
    d = Path(os.environ.get("EYE_LOCKS", "db/locks"))
    d.mkdir(parents=True, exist_ok=True)
    return d


class _Lock:
    """Hold one free lock out of `names`, polling until one frees up."""
    def __init__(self, names: list[str]):
        self.names, self.fh = names, None

    def __enter__(self):
        d = _locks_dir()
        while True:
            for n in random.sample(self.names, len(self.names)):
                fh = open(d / n, "a")
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.fh = fh
                    return n
                except BlockingIOError:
                    fh.close()
            time.sleep(0.25)

    def __exit__(self, *a):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()
        return False


INFLIGHT_CAP = int(os.environ.get("EYE_INFLIGHT_CAP", "4000000"))  # Savant refuses ~4.4M input tokens in flight
STALL_S = float(os.environ.get("EYE_STALL_S", "600"))         # no data line for this long: abandon the attempt, retry


def _guarded(r, t0: float, est: int = 0):
    """The SSE lines of a response, raising TimeoutError (a retryable connection error) when the stream
    stalls (keep-alives but no `data:` for STALL_S). Liveness only: there is no limit on how long an
    attempt may run."""
    stall = STALL_S + est / 2000        # a 3M-token prompt can be quiet for a long prefill: ~+25 min
    last = time.time()
    for raw in r:
        line = raw.decode("utf-8", "replace")
        now = time.time()
        if line.startswith("data:"):
            last = now
        elif now - last > stall:
            raise TimeoutError(f"stream stalled: no data for {int(now - last)} s")
        yield line


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def estimate_in(messages: list[dict], tools: list[dict] | None) -> int:
    return api_tokens(len(json.dumps(messages, ensure_ascii=False)) + len(json.dumps(tools or [])))


class Savant:
    """LLM implementation for Savant. `pool` picks the slot range ("run" or "read")."""

    def __init__(self, pool: str = "run", model: str = MODEL, conn=None, timeout: int = 900,
                 key: str | None = None, prompt_cache_key: str | None = None):
        self.pool, self.model, self.timeout = pool, model, timeout
        self.conn = conn or db.connect()
        self._key = key or Path("~/.config/subq/key").expanduser().read_text().strip()
        self.prompt_cache_key = prompt_cache_key
        self.conn.execute("CREATE TABLE IF NOT EXISTS inflight (id INTEGER PRIMARY KEY, est INTEGER, "
                          "started INTEGER, hb REAL, pid INTEGER)")
        if "pid" not in [r[1] for r in self.conn.execute("PRAGMA table_info(inflight)")]:
            try:
                self.conn.execute("ALTER TABLE inflight ADD COLUMN pid INTEGER")
            except sqlite3.OperationalError:  # another thread added it first
                pass

    # -- coordination ----------------------------------------------------------------
    def _wait_backoff(self):
        while True:
            until = float(db.kv_get(self.conn, "backoff_until", "0") or 0)
            if time.time() >= until:
                return
            time.sleep(min(5.0, until - time.time() + 0.1))

    def _set_backoff(self, seconds: float):
        until = time.time() + seconds
        with db.tx(self.conn):
            cur = float(db.kv_get(self.conn, "backoff_until", "0") or 0)
            if until > cur:
                db.kv_set(self.conn, "backoff_until", str(until))

    def _reserve_tpm(self, est: int):
        """Block until the 60 s window has room, then record a provisional reservation."""
        while True:
            with db.tx(self.conn):
                t = time.time()
                self.conn.execute("DELETE FROM tpm WHERE ts < ?", (t - 120,))
                used = self.conn.execute("SELECT COALESCE(SUM(tokens),0) FROM tpm WHERE ts >= ?",
                                         (t - 60,)).fetchone()[0]
                if used + est <= TPM_LIMIT or used == 0:
                    cur = self.conn.execute("INSERT INTO tpm (ts, tokens) VALUES (?, ?)", (t, est))
                    return cur.lastrowid
            time.sleep(1.0)

    def _inflight_enter(self, est: int) -> int:
        """Wait, first come first served, until Savant's concurrent input-token cap has room for `est`
        (requests across every process on this laptop share the `inflight` table). A big read at the
        head of the queue makes later small calls wait, so it can never starve. Never fails."""
        with db.tx(self.conn):
            cur = self.conn.execute("INSERT INTO inflight (est, started, hb, pid) VALUES (?, 0, ?, ?)",
                                    (est, time.time(), os.getpid()))
        me = cur.lastrowid
        while True:
            with db.tx(self.conn):
                t = time.time()
                self.conn.execute("DELETE FROM inflight WHERE (started = 0 AND hb < ?) OR (started = 1 AND pid IS NULL)",
                                  (t - 120,))  # a running request is removed only when its process is gone (below)
                for (pid,) in self.conn.execute("SELECT DISTINCT pid FROM inflight WHERE pid IS NOT NULL").fetchall():
                    if not _alive(pid):  # a killed process leaves its rows behind: drop them at once
                        self.conn.execute("DELETE FROM inflight WHERE pid = ?", (pid,))
                self.conn.execute("UPDATE inflight SET hb = ? WHERE id = ?", (t, me))
                head = self.conn.execute("SELECT MIN(id) FROM inflight WHERE started = 0").fetchone()[0]
                running = self.conn.execute("SELECT COALESCE(SUM(est),0) FROM inflight WHERE started = 1"
                                            ).fetchone()[0]
                self.conn.execute("DELETE FROM tpm WHERE ts < ?", (t - 120,))
                used = self.conn.execute("SELECT COALESCE(SUM(tokens),0) FROM tpm WHERE ts >= ?", (t - 60,)).fetchone()[0]
                # one queue for both limits: the head waits until the in-flight cap AND the 60 s window have room,
                # and everyone behind it waits too, so a big read cannot be starved by a stream of small calls
                if head == me and (running + est <= INFLIGHT_CAP or running == 0) and (used + est <= TPM_LIMIT or used == 0):
                    self.conn.execute("UPDATE inflight SET started = 1, hb = ? WHERE id = ?", (t, me))
                    self._tpm_row = self.conn.execute("INSERT INTO tpm (ts, tokens) VALUES (?, ?)", (t, est)).lastrowid
                    return me
            time.sleep(1.0)

    def _inflight_exit(self, me: int):
        with db.tx(self.conn):
            self.conn.execute("DELETE FROM inflight WHERE id = ?", (me,))

    def _settle_tpm(self, rowid: int, actual: int):
        self.conn.execute("UPDATE tpm SET tokens = ? WHERE rowid = ?", (actual, rowid))

    # -- the call -----------------------------------------------------------------------
    def _post(self, body: dict, est: int = 0) -> Reply:
        req = urllib.request.Request(API, data=json.dumps(body).encode(), method="POST", headers={
            "Authorization": f"Bearer {self._key}", "Content-Type": "application/json"})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            reply = parse_sse(_guarded(r, t0, est))
        return Reply(text=reply.text, tool_calls=reply.tool_calls, reasoning=reply.reasoning,
                     finish=reply.finish, usage=reply.usage, model=reply.model,
                     ms=int((time.time() - t0) * 1000))

    def chat(self, messages, *, tools=None, max_tokens=6000, job="", purpose="", tid=None,
             agent=None, step=None) -> Reply:
        body = {"model": self.model, "messages": messages, "stream": True, "stream_options": {"include_usage": True}}
        if max_tokens is not None:  # None (owner: no caps): the model stops when it is done
            body["max_tokens"] = max_tokens
        if tools:
            body["tools"] = tools
        if self.prompt_cache_key:
            body["prompt_cache_key"] = self.prompt_cache_key
        est = estimate_in(messages, tools)
        names = [f"slot{i}.lock" for i in POOLS[self.pool]]
        last_err: Exception | None = None
        attempt = n429 = 0
        while True:  # owner: nothing should crash. 429s wait; errors retry with a growing pause (max 5 min)
            gate.check_call()
            self._wait_backoff()
            with _Lock(names):
                big = _Lock([f"big{i}.lock" for i in range(N_BIG)]) if est >= BIG_IN else None
                if big:
                    big.__enter__()
                try:
                    gate.check_call()
                    status = 200
                    me = self._inflight_enter(est)  # FIFO over the in-flight cap and the token window
                    rowid = self._tpm_row
                    try:
                        try:
                            reply = self._post(body, est)
                        finally:
                            self._inflight_exit(me)
                    except urllib.error.HTTPError as e:
                        status = e.code
                        msg = e.read().decode("utf-8", "replace")[:300]
                        self._settle_tpm(rowid, 0)
                        self._ledger(job, tid, agent, step, purpose, est, None, status)
                        if e.code == 429:
                            n429 += 1
                            ra = float(e.headers.get("retry-after") or min(15 * n429, 120))
                            self._set_backoff(ra)
                            last_err = RateLimited(msg, status=429, retry_after=ra)
                            continue
                        if e.code in (500, 502, 503, 504):
                            last_err = LLMError(msg, status=e.code)
                            attempt += 1
                            time.sleep(min(10 * attempt, 300))
                            continue
                        raise LLMError(f"HTTP {e.code}: {msg}", status=e.code)
                    except (http.client.HTTPException, ConnectionError, TimeoutError, OSError) as e:
                        self._settle_tpm(rowid, 0)
                        last_err = LLMError(f"connection: {e!r}")
                        attempt += 1
                        time.sleep(min(10 * attempt, 300))
                        continue
                    self._settle_tpm(rowid, reply.usage.in_tok or est)
                    self._ledger(job, tid, agent, step, purpose, est, reply, status)
                    if (reply.finish == "length" and not (reply.text or "").strip() and not reply.tool_calls
                            and job == "chain" and attempt < MAX_ATTEMPTS - 1 and max_tokens is not None):
                        last_err = LLMError("reasoning used the whole output budget; retried")
                        attempt += 1
                        continue  # an empty, cut-off reply is retried, never handed to the swarm as a turn
                    return reply
                finally:
                    if big:
                        big.__exit__(None, None, None)
        raise last_err or LLMError("exhausted retries")

    def _ledger(self, job, tid, agent, step, purpose, est, reply, status):
        u = reply.usage if reply else None
        db.insert(self.conn, "calls", {
            "call_id": uuid.uuid4().hex[:16], "job": job or "?", "tid": tid, "agent": agent,
            "step": step, "purpose": purpose, "est_in": est,
            "in_tok": u.in_tok if u else None, "cached_tok": u.cached_tok if u else None,
            "out_tok": u.out_tok if u else None, "reason_tok": u.reason_tok if u else None,
            "ms": reply.ms if reply else None, "http": status,
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")})


if __name__ == "__main__":  # smoke test: python3 -m eye.llm
    s = Savant(pool="any")
    r = s.chat([{"role": "user", "content": "Reply with exactly: eye ok"}], max_tokens=50,
               job="smoke", purpose="smoke")
    print(repr(r.text), r.usage, r.ms, "ms")
