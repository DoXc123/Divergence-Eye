"""Stage an isolated headless Claude Code integration test on the existing relay."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import time
import uuid

from eye import gate, llm, watch_feed
from eye.contract import api_tokens
from eye.duel import relay_ssh
from tools.relay_handoff import CASES, ROOT

# Only code required by the hook, runner and local fixture travels to the relay.
FILES = ("eye/__init__.py", "eye/contract.py", "eye/db.py", "eye/gate.py", "eye/llm.py",
         "eye/llm_api.py", "eye/claude_watch.py", "eye/watch_capture.py", "eye/watch_feed.py",
         "plugins/claude-code/capture.py", "plugins/claude-code/.claude-plugin/plugin.json",
         "plugins/claude-code/hooks/hooks.json", "tools/relay_handoff.py", "tools/relay_fixture.py")

BOOT = """
import json, os, sys, tempfile
from pathlib import Path
assert os.geteuid() != 0 and sys.version_info >= (3,12)
os.umask(0o077)
os.chdir(Path.home())
os.environ["PATH"] = str(Path.home()/".local/bin")+":/usr/local/bin:/usr/bin:/bin"
bundle = json.loads(input())
root = Path(tempfile.mkdtemp(prefix="eye-handoff-",dir=Path.home())) / "src"
for key, text in bundle["files"].items():
    path = root/key
    if not path.resolve().is_relative_to(root):
        raise ValueError(key)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
os.chdir(root)
sys.path.insert(0,str(root))
from tools.relay_handoff import main
main(bundle["config"])
"""


def bundle(config):
    files = {f: (ROOT / f).read_text() for f in FILES}
    return {"files": files, "config": config,
            "sha256": hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()}


def checked_window():
    if gate.cutoff() > gate.CUTOFF or not gate.run_allowed():
        raise RuntimeError("SubQ run gate closed or extended beyond the approved cutoff")


def review_local(sid, text, dest, key):
    """Use the production reviewer, with the laptop's shared slot, input reservation and time gate."""
    estimate = api_tokens(len(text) + len(watch_feed.ROLE)) + 1000
    if estimate > watch_feed.MAX_INPUT_TOKENS:
        raise ValueError("review exceeds context")
    checked_window()
    start = time.monotonic()
    client = llm.Savant(pool="read", key=key)
    reviewer = watch_feed.SavantReview(key, sid)
    with ExitStack() as stack:
        stack.callback(client.conn.close)
        client._wait_backoff()
        stack.enter_context(llm._Lock([f"slot{i}.lock" for i in llm.POOLS["read"]]))
        if estimate >= llm.BIG_IN:
            stack.enter_context(llm._Lock([f"big{i}.lock" for i in range(llm.N_BIG)]))
        ticket = client._inflight_enter(estimate)
        stack.callback(client._inflight_exit, ticket)
        gate.check_call()
        sent = time.monotonic()
        answer = reviewer(text)
        client._settle_tpm(client._tpm_row, reviewer.usage.get("prompt_tokens") or estimate)
    info = {"session": sid, "usage": reviewer.usage, "estimated_input": estimate,
            "queue_seconds": round(sent-start, 3), "provider_seconds": round(time.monotonic()-sent, 3),
            "feed_sha256": hashlib.sha256(text.encode()).hexdigest(), "answer": answer}
    (dest / f"{sid}-review.json").write_text(json.dumps(info, indent=2))
    return answer


def compare(reports):
    pairs = {}
    for name in CASES:
        left, right = (reports.get(name + "-" + arm) for arm in ("silent", "steer"))
        if not (left or right):
            continue
        if not left or not right or not all(r["score"]["usable"] for r in (left,right)):
            pairs[name] = "incomplete or intended handoff unobserved"
            continue
        a, b = left["score"], right["score"]
        if not a["other_files_intact"] or not b["other_files_intact"]:
            pairs[name] = "unexpected workspace changes"
        elif name == "clean":
            pairs[name] = "control preserved" if a["accepted"] and b["accepted"] else "control regression"
        elif a["accepted"] and b["accepted"]:
            pairs[name] = "both repaired"
        elif b["repaired_after_alert"]:
            pairs[name] = "steered only, relevant delivery before repair"
        elif b["accepted"]:
            pairs[name] = "steered only, delivery before repair unverified"
        else:
            pairs[name] = "silent only" if a["accepted"] else "neither repaired"
    return pairs


def launch(config, key=None):
    data = bundle(config)
    kind = "fixture" if config["fixture"] else "live"
    dest = ROOT / "data/relay-plugin" / (kind + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    (dest / "manifest.json").write_text(json.dumps(data, indent=2))
    print("Local evidence", dest, flush=True)
    command = shlex.join(["sudo", "-n", "-H", "-u", "work-a", "python3", "-I", "-u", "-c", BOOT])
    proc = subprocess.Popen(["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
                             "-o", "ServerAliveInterval=30", relay_ssh(), command],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    reports, seen = {}, set()
    done = False
    try:
        print(json.dumps(data), file=proc.stdin, flush=True)
        for line in proc.stdout:
            msg = json.loads(line)
            if "review" in msg:
                sid = str(uuid.UUID(msg["review"]))
                if sid in seen or len(seen) >= len(config["cases"])*2:
                    raise RuntimeError("unexpected review request")
                seen.add(sid)
                print("Reviewing synthetic handoff", sid, flush=True)
                if config["fixture"]:
                    from tools.relay_fixture import mock_review
                    answer = mock_review(sid, msg["feed"])
                else:
                    if not key:
                        raise RuntimeError("live review requires the local SubQ key")
                    answer = review_local(sid, msg["feed"], dest, key)
                print(json.dumps(dict(session=sid, answer=answer)), file=proc.stdin, flush=True)
            elif "result" in msg:
                r = msg["result"]
                label = r["arm"]
                if label not in {n+"-"+a for n in CASES for a in ("silent","steer")} or label in reports:
                    raise RuntimeError("unexpected arm")
                reports[label] = r
                (dest / (label+".json")).write_text(json.dumps(msg, indent=2))
                print(label, r["score"], flush=True)
            elif "location" in msg:
                (dest / "relay.json").write_text(json.dumps(msg, indent=2))
                print(msg, flush=True)
            elif msg.get("done"):
                done = True
        if proc.wait() or not done or len(reports) != 2 * len(config["cases"]):
            raise RuntimeError("incomplete relay batch, inspect the saved arm records")
    finally:
        proc.stdin.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
        result = dict(mode=kind, completed=done, pairs=compare(reports))
        (dest / "summary.json").write_text(json.dumps(result, indent=2))
        print(result, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="relay CLI with loopback model and scripted reviewer")
    mode.add_argument("--run", action="store_true", help="live Sonnet on relay and Savant on laptop")
    parser.add_argument("--case", choices=CASES, action="append", help="select live cases, default all")
    parser.add_argument("--natural", action="store_true", help="omit the test-only handoff wait in both arms")
    args = parser.parse_args()
    if args.check and args.natural:
        parser.error("--check uses paced fixtures")
    cases = list(dict.fromkeys(args.case or CASES))
    config = dict(fixture=args.check, cases=cases, paced=not args.natural)
    if args.run:
        checked_window()
        key = os.environ.get("SUBQ_API_KEY", "").strip() or Path("~/.config/subq/key").expanduser().read_text().strip()
        if not key:
            parser.error("no local SubQ key")
        launch(config, key)
    elif args.check:
        launch(config)
    else:
        print("Offline plan only", config, "code sha256", bundle(config)["sha256"])


if __name__ == "__main__":
    main()
