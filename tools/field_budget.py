"""One private Savant ledger for the entire field study. Costs are estimated nanodollars."""
import http.client
import json
import random
import sqlite3
import threading
import time

from eye import mission, project_review
from tools import campaign
from tools.field_rate import Rate, SLOTS, OUTPUT, RPM

REVIEW = 5 * campaign.NANO


class Halt(Exception):
    pass


def usage(db):
    return [dict(day=d+1, calls=n, estimated_usd=cost/campaign.NANO, reviewer_usd=review/campaign.NANO,
                 input_tokens=inputs, output_tokens=outputs, pending=pending, errors=errors)
            for d, n, cost, review, inputs, outputs, pending, errors in db.execute("""
        SELECT day,count(*),sum(cost),sum(cost*review),sum(input),sum(output),
               sum(state='reserved'),sum(state NOT IN ('ok','reserved')) FROM calls GROUP BY day""")]


class Ledger:
    def __init__(self, folder, plan):
        self.folder, self.plan = folder, plan
        self.lock = threading.Lock()
        self.db = sqlite3.connect(folder / "calls.db", check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self.db:
            self.db.execute("""CREATE TABLE IF NOT EXISTS calls(
              id INTEGER PRIMARY KEY, job TEXT, hash TEXT, day INTEGER, sent REAL, seconds REAL,
              review INTEGER, cost INTEGER, tokens INTEGER, maxout INTEGER, input INTEGER DEFAULT 0,
              output INTEGER DEFAULT 0, cached INTEGER DEFAULT 0, state TEXT, answer TEXT)""")
            crashed = self.db.execute("UPDATE calls SET state='interrupted' WHERE state='reserved'").rowcount
        marker = folder / "running"
        self.rate = Rate(folder, crashed or marker.exists())
        marker.touch()
        self.shutdown = threading.Event()

    def monitor(self):
        while not self.shutdown.wait(15):
            with self.lock:
                now = time.time()
                self.rate.tick(self.db, now)
                # Recycle a stuck transport after twice the longest API deadline.
                if self.db.execute("SELECT 1 FROM calls WHERE state='reserved' AND sent<?", (now-1000,)).fetchone():
                    import os
                    os._exit(75)

    def close(self):
        self.shutdown.set()
        self.db.close()

    def ready(self):
        while True:
            now = time.time()
            if now < self.plan["start"] or now >= self.plan["end"] or (self.folder / "STOP").exists():
                raise Halt
            if not (self.folder / "PAUSE").exists():
                return now
            time.sleep(1)

    def reserve(self, job, key, amount, estimate, limit):
        review = job.endswith("/review")
        while True:
            self.ready()
            with self.lock, self.db:
                now = time.time()
                self.rate.tick(self.db, now)
                rate = self.rate.state
                slots = rate["effective"]
                day = int((now-self.plan["start"]) // campaign.DAY)
                if day not in (0, 1) or (self.folder / "STOP").exists():
                    raise Halt
                if (self.folder / "PAUSE").exists():
                    continue
                total, daily, reviews = self.db.execute("""SELECT coalesce(sum(cost),0),
                    coalesce(sum(cost*(day=?)),0),coalesce(sum(cost*review),0) FROM calls""", (day,)).fetchone()
                if total+amount > campaign.TOTAL or review and reviews+amount > REVIEW:
                    raise Halt
                count, inputs, outputs = self.db.execute("""SELECT count(*),
                    coalesce(sum(CASE WHEN input>0 THEN input ELSE tokens END),0),
                    coalesce(sum(CASE WHEN output>0 THEN output ELSE maxout END),0)
                    FROM calls WHERE sent>=?""", (now-60,)).fetchone()
                active, inflight = self.db.execute("""SELECT count(*),coalesce(sum(tokens),0)
                    FROM calls WHERE state='reserved'""").fetchone()
                if daily+amount > campaign.DAILY:
                    if day == 1 and not active:
                        raise Halt
                    delay = 5
                elif (now < rate["retry_at"] or active >= slots or count >= RPM*slots//SLOTS
                      or max(inputs, inflight)+estimate > max(estimate, rate["input_per_minute"])
                      or outputs+limit > OUTPUT*slots//SLOTS):
                    delay = 0.4
                else:
                    return self.db.execute("""INSERT INTO calls(job,hash,day,sent,review,cost,tokens,maxout,state)
                        VALUES(?,?,?,?,?,?,?,?,'reserved')""",
                        (job, key, day, now, review, amount, estimate, limit)).lastrowid
            time.sleep(delay)

    def call(self, job, role, payload, *, meter=None, reference=None, max_output=None, probe=False):
        long = reference is not None
        assessment = job == "assessor/review"
        limit = 4096 if assessment else 3072 if long else 1600
        if max_output is not None:
            if type(max_output) is not int or not 1 <= max_output <= 8192:
                raise ValueError("Invalid study output allowance")
            limit = max_output
        extended = long or probe or limit > 4096
        client = project_review.Savant(project_review.model_key(), timeout=480 if extended else 180 if assessment else 32,
                                       socket_timeout=180 if extended or assessment else 25, request_bytes=4_000_000)
        messages = [dict(role="system", content=role), dict(role="user", content=mission.canonical(payload))]
        key = mission.digest(messages if max_output is None else [messages, limit, probe])
        with self.lock:
            past = self.db.execute("SELECT * FROM calls WHERE job=? ORDER BY id", (job,)).fetchall()
        if past:
            last = past[-1]
            if last["hash"] != key:
                raise ValueError("Request changed on resume")
            if last["state"] == "ok" or probe and last["state"] == "length":
                return json.loads(last["answer"])
            if last["state"] not in ("429", "transient", "interrupted", "context") or len(past) >= 5:
                raise ValueError("Earlier dispatch failed or was interrupted")
        for attempt in range(len(past), 5):
            ident = local = None
            answer = None
            state = "failed"
            cost = amount = inputs = outputs = cached = 0

            def reserve(body, output_limit):
                nonlocal ident, local, cost, amount, start
                upper = len(body)+4096
                estimate = upper if not long else min(upper, int(reference*1.18)+16000)
                amount = cost = upper*100+output_limit*500
                ident = self.reserve(job, key, amount, estimate, output_limit)
                if meter:
                    local = meter[0](body, output_limit)
                start = time.monotonic()
                return ident

            def settle(number, tokens, elapsed):
                nonlocal cost, inputs, outputs, cached
                inputs, outputs, cached = tokens.in_tok, tokens.out_tok, tokens.cached_tok
                if inputs and outputs:
                    cost = campaign.bill(project_review.usage_dict(tokens))
                    if meter:
                        meter[1](local, tokens, elapsed)

            start = time.monotonic()
            try:
                try:
                    reply = client(messages, limit=limit, reserve=reserve, settle=settle)
                except project_review.IncompleteSavantResponse as exc:
                    if exc.reply.finish != "length":
                        raise
                    state = "length"
                    if not probe:
                        raise ValueError("Output limit exhausted") from None
                    reply = exc.reply
                if probe:
                    if state != "length":
                        state = "ok"
                    answer = dict(finish=reply.finish, max_tokens=limit, input=inputs, output=outputs,
                                  reasoning_tokens=reply.usage.reason_tok, text=reply.text,
                                  message_digest=mission.digest(messages))
                    return answer
                try:
                    answer = project_review.model_json(reply.text)
                except ValueError:
                    if not (long or assessment):
                        raise
                    state = "context"
                    continue
                state = "ok"
                return answer
            except (OSError, http.client.HTTPException, project_review.IncompleteSavantResponse):
                state = "transient"
            except ValueError as exc:
                if str(exc) == "Savant HTTP 429":
                    state, cost = "429", 0
                elif str(exc) in ("Savant HTTP 408", "Savant HTTP 500", "Savant HTTP 502",
                                  "Savant HTTP 503", "Savant HTTP 504"):
                    state = "transient"
                else:
                    if str(exc) in ("Savant HTTP 401", "Savant HTTP 402", "Savant HTTP 403"):
                        (self.folder / "PAUSE").touch()
                    raise
            finally:
                if ident is not None:
                    with self.lock, self.db:
                        if state in ("429", "transient"):
                            self.rate.reduce(time.time(), state)
                        if cost > amount:
                            (self.folder / "PAUSE").touch()
                        self.db.execute("""UPDATE calls SET state=?,seconds=?,cost=?,input=?,output=?,
                            cached=?,answer=? WHERE id=?""", (state, time.monotonic()-start, cost, inputs,
                            outputs, cached, json.dumps(answer), ident))
            time.sleep(random.uniform(1, 2)*2**attempt)
        raise ValueError("Retry limit reached")
