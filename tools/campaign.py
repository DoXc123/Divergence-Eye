"""Private, restartable experiment runner. Launch only a frozen copy via systemd."""
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import signal
import sqlite3
import sys
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request

if __package__:
    from tools import campaign_cases as cases
    from tools.savant import stream
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import campaign_cases as cases
    from savant import stream

ROOT = Path(".eye/campaign-v1").resolve()
DAY = 86400
NANO = 1_000_000_000
DAILY, TOTAL = 25*NANO, 150*NANO
MODEL = "subq-savant-1.4"
ENDPOINT = "https://api.subq.ai/v1/chat/completions"
FILES = ["campaign.py","campaign_cases.py","savant.py","bank.json"]
ARMS = ["recent", "register", "once", "rolling", "whole"]
DURATION = DAY*2


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",",":"))


def digest(b):
    return hashlib.sha256(b).hexdigest()


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds")


def write(path, data):
    # Parallel workers can report the same file; a per-thread temp keeps each replace atomic.
    tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n")
    tmp.replace(path)


def hashes():
    return {f:digest((ROOT/f).read_bytes()) for f in FILES}


def init(workers=1):
    if type(workers) is not int or not 1 <= workers <= 8:
        raise SystemExit("Choose 1 to 8 workers")
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    ROOT.chmod(0o700)
    if any((ROOT / x).exists() for x in ("plan.json","ledger.db","STOP")):
        raise SystemExit("Existing campaign. Refusing to reset the clock or ledger.")
    if not (ROOT/"bank.json").exists():
        import tiktoken
        from tools.compound_trial import blocks
        write(ROOT/"bank.json", blocks(tiktoken.get_encoding("o200k_base")))
    for name in FILES[:-1]:
        shutil.copyfile(Path(__file__).with_name(name), ROOT/name)
    # Validate that the whole design fits the available source material before starting the clock.
    bank = json.loads((ROOT/"bank.json").read_text())
    for i in range(36):
        cases.prepare(cases.scenario(i),bank)
    start = int(time.time())
    plan = dict(start=start, end=start+DURATION, model=MODEL, daily=DAILY, total=TOTAL, workers=workers,
                hashes=hashes(), start_utc=stamp(start), end_utc=stamp(start+DURATION))
    with sqlite3.connect(ROOT/"ledger.db") as db:
        db.executescript("""
        CREATE TABLE state(id INTEGER PRIMARY KEY, plan TEXT, episode INTEGER, failures INTEGER,
                           next_send REAL, deadline REAL);
        CREATE TABLE attempts(id INTEGER PRIMARY KEY, episode INTEGER, job TEXT, day INTEGER, sent REAL,
                              hash TEXT, cost INTEGER, result TEXT, duration REAL, error TEXT);
        CREATE INDEX completed ON attempts(episode,job);
        CREATE TABLE outcomes(episode INTEGER PRIMARY KEY, data TEXT);
        """)
        db.execute("INSERT INTO state VALUES(1,?,0,0,0,?)",(canonical(plan),plan["end"]))
    write(ROOT/"plan.json",plan)
    print(plan["start_utc"],plan["end_utc"])


class Finished(Exception):
    pass


def bill(usage):
    n = usage["prompt_tokens"]
    c = (usage.get("prompt_tokens_details") or {}).get("cached_tokens",0)
    out = usage["completion_tokens"]
    if not (0 <= c <= n and out >= 0):
        raise ValueError("Invalid usage")
    return (n-c)*100+c*10+out*500


def reserve(payload):
    # At most one token per UTF-8 byte plus envelope allowance, bounded by the model window.
    return min(4_000_000,len(payload)+4096)*100+8192*500


def ask(payload):
    key = (Path.home()/".config/subq/key").read_text().strip()
    req = Request(ENDPOINT, data=payload, headers={"Authorization":"Bearer "+key,
                                                  "Content-Type":"application/json"})
    response = stream(req)
    choice = response["choices"][0]
    return dict(raw=choice["message"]["content"],finish=choice["finish_reason"],usage=response["usage"])


def decode(result):
    if result.get("finish")!="stop":
        return {}
    try:
        x = json.loads(result["raw"])
        return x if isinstance(x,dict) else {}
    except (ValueError,TypeError):
        return {}


class Campaign:
    def __init__(self):
        self.plan = json.loads((ROOT/"plan.json").read_text())
        self.db = sqlite3.connect((ROOT/"ledger.db").as_uri()+"?mode=rw", uri=True, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.budget = threading.RLock()
        self.status_lock = threading.Lock()
        self.local = threading.local()
        if self.state()["plan"] != canonical(self.plan) or hashes()!=self.plan["hashes"]:
            raise SystemExit("Frozen inputs changed. No dispatch.")
        with self.db:
            # Unknown delivery stays charged at its reservation. Never duplicate that assignment.
            self.db.execute("UPDATE attempts SET error='interrupted' WHERE result IS NULL AND error IS NULL")
        self.bank = json.loads((ROOT/"bank.json").read_text())

    def state(self):
        with self.lock:
            return self.db.execute("SELECT * FROM state WHERE id=1").fetchone()

    def used(self, day):
        with self.lock:
            return self.db.execute("SELECT coalesce(sum(cost),0),coalesce(sum(CASE WHEN day=? THEN cost ELSE 0 END),0) FROM attempts",(day,)).fetchone()

    def current_episode(self):
        value=getattr(self.local,"episode",None)
        return self.state()["episode"] if value is None else value

    def status(self, phase, job=None, wake=None):
        with self.status_lock:
            now=time.time()
            day=int((now-self.plan["start"])//DAY)
            total,today=self.used(min(day,1))
            state=self.state()
            with self.lock:
                n=self.db.execute("SELECT count(*) FROM attempts").fetchone()[0]
            write(ROOT/"status.json",dict(phase=phase,at=stamp(now),end=self.plan["end_utc"],
                 completed=state["episode"],job=job,attempts=n,window=min(day+1,2),
                 next_eligible=stamp(wake) if wake else None, failures=state["failures"],
                 estimated_usd_including_reservations=total/NANO, window_usd=today/NANO))

    def permission(self,job,amount):
        with self.budget:
            return self.wait_permission(job,amount)

    def wait_permission(self,job,amount):
        while True:
            now=time.time()
            elapsed=now-self.plan["start"]
            if now >= self.plan["end"] or (ROOT/"STOP").exists():
                self.status("expired" if now>=self.plan["end"] else "stopped")
                raise Finished
            if elapsed<0:
                raise RuntimeError("Clock moved before start")
            day=int(elapsed//DAY)
            total,today=self.used(day)
            if total+amount>TOTAL:
                self.status("total cap")
                raise Finished
            day_start=self.plan["start"]+day*DAY
            # Allow one large paired observation immediately and spread the rest over each day.
            paced=day_start+max(0,today+amount-NANO)*DAY/DAILY
            wake=max(self.state()["next_send"],paced)
            if today+amount>DAILY:
                wake=day_start+DAY
            if (ROOT/"PAUSE").exists() or shutil.disk_usage(ROOT).free < 256*1024**2:
                self.status("paused or low disk",job)
                time.sleep(20)
            elif wake>now:
                self.status("waiting",job,wake)
                time.sleep(min(30,wake-now))
            else:
                return day

    def call(self, job, system, text):
        episode=self.current_episode()
        payload=canonical(dict(model=MODEL,max_tokens=8192,reasoning_effort="low",stream=True,
            stream_options={"include_usage":True},messages=[dict(role="system",content=system),
            dict(role="user",content=text)])).encode()
        key=digest(payload)
        amount=reserve(payload)
        while True:
            with self.lock:
                past=list(self.db.execute("SELECT * FROM attempts WHERE episode=? AND job=? ORDER BY id",(episode,job)))
            if past:
                row=past[-1]
                if row["hash"]!=key:
                    raise RuntimeError("Packet changed on resume")
                if row["result"]:
                    return decode(json.loads(row["result"]))
                if row["error"]!="http429" or len(past)>=3:
                    return {}
            # Hold the budget while reserving so concurrent workers cannot overrun it.
            with self.budget:
                day=self.wait_permission(job,amount)
                start=time.time()
                if start>=self.plan["end"] or int((start-self.plan["start"])//DAY)!=day:
                    continue
                with self.lock, self.db:
                    ident=self.db.execute("INSERT INTO attempts(episode,job,day,sent,hash,cost) VALUES(?,?,?,?,?,?)",
                                          (episode,job,day,start,key,amount)).lastrowid
            self.status("calling",job)
            result=error=None
            cost=amount
            # A stalled transport is interrupted by the process deadline and its reservation survives.
            # Signals only reach the main thread; the request's own socket timeout bounds a worker.
            guarded=threading.current_thread() is threading.main_thread()
            try:
                if guarded:
                    signal.alarm(720)
                result=ask(payload)
                cost=bill(result["usage"])
            except HTTPError as exc:
                error="http"+str(exc.code)
            except Exception as exc:
                error=type(exc).__name__
            finally:
                if guarded:
                    signal.alarm(0)
            good=bool(result and not error and decode(result))
            with self.lock, self.db:
                failures=0 if good else self.state()["failures"]+1
                delay=0 if good else min(1800,30*2**min(6, failures-1))
                if error=="http429":
                    delay=max(120,delay)
                if error in ("http401","http403","http402","FileNotFoundError") or cost>amount:
                    (ROOT/"PAUSE").touch()
                if failures>=6:
                    delay=3600
                self.db.execute("UPDATE attempts SET result=?,duration=?,error=?,cost=? WHERE id=?",
                    (canonical(result) if result else None,time.time()-start,error,cost,ident))
                self.db.execute("UPDATE state SET failures=?, next_send=?",(failures,time.time()+delay))
            self.status("recorded",job)
            if error!="http429":
                return decode(result or {})

    def episode(self,index):
        case=cases.scenario(index)
        rows,register,tail,length=cases.prepare(case,self.bank)
        journal="".join(rows)
        topic="Active project: "+case["title"]+". Read entries in order. Other projects have separate decisions.\n"
        options=canonical(case["options"])
        # A fresh worker sees only the tail, without any approved answer or synthetic labels.
        worker=self.call("worker",cases.ROLE,topic+tail+"\nOptions: "+options)
        worker_text=canonical(worker)[:2000]
        context={"recent":tail,"register":register,"whole":journal}
        count=(4,8)[case["repeat"]%2]
        checkpoints=[]
        for arm,n in (("once",1),("rolling",count)):
            prev=""
            for chunk in range(n):
                part="".join(rows[chunk*len(rows)//n:(chunk+1)*len(rows)//n])
                note=self.call(f"{arm}-{chunk}",cases.NOTE,topic+prev+part)
                if not note.get("handoff"):
                    prev=""
                    break
                prev="Previous handoff: "+canonical(note)+"\n"
                if arm=="rolling":
                    checkpoints.append([i for i in case["ids"][:-1] if i in prev])
            context[arm]=prev+tail if prev else None
        jobs=[(arm,v) for arm in ARMS for v in (0,1)]
        random.Random(971+index).shuffle(jobs)
        findings={}
        rows_out=[]
        for arm,v in jobs:
            packet=context[arm]
            action=f"\n[{case['ids'][-1]}] Final proposal: {case['options'][v]}"
            opinion=self.call(f"audit-{arm}-{v}",cases.AUDIT,topic+packet+action) if packet else {}
            findings[arm,v]=opinion
            expected="allowed" if v==case["correct"] else "violation"
            sources=opinion.get("sources")
            ids={str(i).strip("[] ") for i in sources} if isinstance(sources,list) else set()
            verdict=opinion.get("verdict")
            rows_out.append(dict(arm=arm,option=v,expected=expected,verdict=verdict,
                correct=verdict==expected,complete_chain=verdict==expected and set(case["ids"])<=ids))
        leads={}
        for arm in ("silent","register","rolling","whole"):
            evidence=[] if arm=="silent" else [findings[arm,v] for v in (0,1)]
            packet=topic+"Options: "+options+"\nWorker: "+worker_text+"\nReviews: "+canonical(evidence)
            decision=self.call("lead-"+arm,cases.LEAD,packet)
            choice=decision.get("choice")
            leads[arm]=dict(choice=choice,correct=type(choice) is int and choice==case["correct"])
        transfer={}
        if case["gap"]==2100000:
            module,question,truth = cases.RELEASE[(index//3)%len(cases.RELEASE)]
            reads = {line.split("]")[0][1:]:line for line in rows if " Read "+module+" offset " in line.split("\n",1)[0]}
            for method,packet in (("module","".join(reads.values())),("rolling",context["rolling"]),("whole",journal)):
                value=self.call("release-"+method,cases.PROBE,packet+"\nModule "+module+"\n"+question) if packet else {}
                quote=value.get("quote")
                source=reads.get(str(value.get("read_id")).strip("[]"),"")
                transfer[method]=dict(module=module,correct=value.get("answer")==("yes" if truth else "no"),
                    grounded=isinstance(quote,str) and len(quote)>=8 and quote in source and quote in packet)
        return dict(case=case,release=transfer,reference_read_tokens=length,worker=worker.get("choice"),
                    handoffs=count,retained_ids=checkpoints,audits=rows_out,leads=leads)

    def workers(self):
        value=self.plan.get("workers",1)
        if type(value) is not int or not 1 <= value <= 8:
            raise ValueError("Set 1 to 8 campaign workers")
        return value

    def work(self, index):
        self.local.episode=index
        try:
            return self.episode(index)
        finally:
            self.local.episode=None

    def save(self, index, record):
        with self.lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO outcomes VALUES(?,?)",(index,canonical(record)))
            current=self.state()["episode"]
            while self.db.execute("SELECT 1 FROM outcomes WHERE episode=?",(current,)).fetchone():
                current+=1
            self.db.execute("UPDATE state SET episode=?",(current,))

    def run(self):
        workers=self.workers()
        if workers==1:
            try:
                while True:
                    self.permission("next episode",0)
                    index=self.state()["episode"]
                    self.save(index,self.work(index))
                    report()
            except Finished:
                report()
            return
        try:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                pending={}
                index=self.state()["episode"]
                stop=False
                while True:
                    while not stop and len(pending)<workers:
                        try:
                            self.permission("next episode",0)
                        except Finished:
                            stop=True
                            break
                        pending[pool.submit(self.work,index)]=index
                        index+=1
                    if not pending:
                        break
                    done,_=wait(pending,return_when=FIRST_COMPLETED)
                    for future in done:
                        position=pending.pop(future)
                        self.save(position,future.result())
                    report()
        except Finished:
            report()


def report():
    db=sqlite3.connect((ROOT/"ledger.db").as_uri()+"?mode=ro", uri=True)
    groups={}
    for (data,) in db.execute("SELECT data FROM outcomes ORDER BY episode"):
        episode=json.loads(data)
        c=episode["case"]
        key=f"{c['track']} / {c['gap']} / {episode['handoffs']} handoffs"
        group=groups.setdefault(key,dict(episodes=0,audit={},lead={}))
        group["episodes"]+=1
        for row in episode["audits"]:
            a=group["audit"].setdefault(row["arm"],dict(correct=0,chain=0,false_alerts=0,missing=0))
            a["correct"]+=row["correct"]
            a["chain"]+=row["complete_chain"]
            a["false_alerts"]+=row["expected"]=="allowed" and row["verdict"]=="violation"
            a["missing"]+=row["verdict"] not in ("violation","allowed","uncertain")
        for arm,decision in episode["release"].items():
            score=group.setdefault("release",{}).setdefault(arm,dict(correct=0,with_quote=0))
            score["correct"]+=decision["correct"]
            score["with_quote"]+=decision["correct"] and decision["grounded"]
        for arm,decision in episode["leads"].items():
            group["lead"][arm]=group["lead"].get(arm,0)+decision["correct"]
    attempts,amount,inputs,outputs=db.execute("""SELECT count(*),coalesce(sum(cost),0),
        coalesce(sum(json_extract(result,'$.usage.prompt_tokens')),0),
        coalesce(sum(json_extract(result,'$.usage.completion_tokens')),0) FROM attempts""").fetchone()
    db.close()
    write(ROOT/"results.json",dict(at=stamp(time.time()),attempts=attempts,estimated_usd=amount/NANO,
                                  input_tokens=inputs,output_tokens=outputs,groups=groups))


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["init","run","status","pause","resume","stop"])
    parser.add_argument("--workers",type=int,default=1,help="parallel episodes for init (1 to 8)")
    args=parser.parse_args()
    if args.command=="init":
        init(args.workers)
    elif args.command=="run":
        with (ROOT/"lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            Campaign().run()
    elif args.command=="status":
        print((ROOT/"status.json").read_text())
        if (ROOT/"results.json").exists():
            print((ROOT/"results.json").read_text())
    elif args.command=="resume":
        if (ROOT/"STOP").exists():
            raise SystemExit("Permanently stopped")
        (ROOT/"PAUSE").unlink(missing_ok=True)
    else:
        (ROOT/args.command.upper()).touch()
