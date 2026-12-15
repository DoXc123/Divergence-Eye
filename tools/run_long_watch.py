"""Opt-in synthetic SubQ trial. Never reads a user workspace or existing watcher journal."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
from pathlib import Path
import tempfile
import time
import urllib.request

from eye import watch_feed
from eye.claude_watch import take_steering
from tools import long_watch as study
from tools.savant import API, stream


def request(key, body, start):
    item = dict(hash=study.digest(body), start=round(time.monotonic() - start, 3))
    try:
        req = urllib.request.Request(API, data=json.dumps(dict(
            **body, stream=True, stream_options={"include_usage":True})).encode(),
            headers={"Authorization":"Bearer " + key, "Content-Type":"application/json"})
        response = stream(req)
        choice = response["choices"][0]
        item.update(usage=response["usage"], finish=choice["finish_reason"], raw=choice["message"]["content"])
        if item["finish"] == "stop":
            item["answer"] = json.loads(item["raw"])
    except Exception as exc:
        item["error"] = type(exc).__name__ + (str(exc.code) if hasattr(exc, "code") else "")
    item["end"] = round(time.monotonic() - start, 3)
    return item


def collect(run, directory, key):
    rows, truth, pairs = study.case(run)
    session = rows[0]["session"]
    output = directory / str(run)
    output.mkdir()
    def save(name, value):
        (output / (name + ".json")).write_text(json.dumps(value, indent=2) + "\n")

    indices = {arm:study.select(rows, arm) for arm in study.ARMS}
    save("plan",dict(history=study.digest(rows), key=study.digest(truth), batches=pairs,
                     selected={k:study.digest(v) for k,v in indices.items()}))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        db = {arm:root / (arm + ".sqlite") for arm in ("whole", "compact")}
        for path in db.values():
            watch_feed.record_many(path, ((e, None) for e in rows))
        for arm in study.LIVE:
            (root / arm).mkdir()
        start = time.monotonic()
        def now():
            return round(time.monotonic() - start, 3)

        def audit(arm):
            record = {}
            def evaluate(text):
                if arm == "compact":
                    lines = text.splitlines()
                    text = "\n".join(lines[i] for i in indices[arm])
                record.update(request(key, study.review_packet(text), start))
                evaluate.usage = record.get("usage")
                if "answer" not in record:
                    raise ValueError("No complete review")
                return record["answer"]

            try:
                if arm in db:
                    watch_feed.review_session(db[arm], session, evaluate, every=0,
                                              force=True, steer=True, out=io.StringIO())
                else:
                    evaluate(study.feed(rows, indices[arm]))
            except Exception as exc:
                record["review_error"] = type(exc).__name__
            record["ready"] = now()
            save(arm, record)
            print(run, arm, record.get("finish",record.get("error")), record["ready"],
                  (record.get("usage") or {}).get("prompt_tokens"), flush=True)

        def lead(arm):
            steps, findings = [], []
            for j, pair in enumerate(pairs):
                # Parent hook at each real batch boundary. Do not pause for the reviewer.
                checkpoint = now()
                delivery = take_steering(db[arm], session, "PostToolUse") if arm in db else None
                if delivery:
                    findings.append(delivery[0])
                packet = study.lead_packet(pair, truth, findings)
                record = request(key, packet, start)
                answer = record.get("answer", {})
                if set(answer) != set(pair) or not all(isinstance(v, str) for v in answer.values()):
                    record["invalid"] = True
                    answer = {k:truth[k]["proposed"] for k in pair}
                (root / arm / f"part{j}.json").write_text(json.dumps(answer))
                steps.append(dict(checkpoint=checkpoint, delivery=delivery[0] if delivery else None,
                                  request=record, written=now()))
                save(arm + "-lead", steps)
            print(run, arm, "lead finished", now(), "hooks", len(findings), flush=True)

        with ThreadPoolExecutor(max_workers=5) as pool:
            jobs = [pool.submit(audit, a) for a in db] + [pool.submit(lead, a) for a in study.LIVE]
            for job in jobs:
                job.result()
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(audit, ("search", "recent")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send", action="store_true", help="send up to 160 synthetic Savant calls")
    parser.add_argument("--out", type=Path, required=True, help="new directory for receipts")
    args = parser.parse_args()
    if not args.send:
        parser.error("Use --send only for a new metered study. Replay is offline.")
    key = Path("~/.config/subq/key").expanduser().read_text().strip()
    args.out.mkdir(parents=True)
    for run in range(len(study.LENGTHS)):
        collect(run, args.out, key)


if __name__ == "__main__":
    main()
