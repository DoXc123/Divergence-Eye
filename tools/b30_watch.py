"""One-shot read-only watchdog. Exit on completion, failure, stale progress or a deadline."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import time

from eye import gate
from tools.focus_status import read
from tools.recheck_detection import CHAINS


def state(root, pair, now, stale, retrieval=True):
    logs = root / "logs"
    live = root / "live"
    first, second = pair
    messages = []
    waiting = []
    issues = []
    for cid in pair:
        arm = live / cid
        log = logs / f"{cid}.log"
        checkpoints = list(arm.glob("checkpoint-p*.json"))
        files = [log, *arm.glob("*.json*"), *(root/"chains"/cid).glob("p*.json"),
                 *(root/"transcripts").glob(f"{cid}p*/events*.jsonl")]
        tail = log.read_text(errors="replace")[-3000:] if log.exists() else ""
        if any(s in tail for s in ("chain stopped", "Traceback (most recent call last)", "agent review failed", ": failed;")):
            issues.append(f"{cid} failed, see {log}")
        if any(not read(p).get("review", {}).get("usable") for p in checkpoints):
            issues.append(f"{cid} has an unusable audit")
        if not (arm / "outcome.json").exists():
            waiting.append(cid)
            latest = max((p.stat().st_mtime for p in files if p.exists()), default=0)
            if now - latest >= stale:
                issues.append(f"{cid} no file progress for {int((now-latest)/60)} min, inspect inflight calls")
        messages.append(f"{cid} audits={len(checkpoints)}")
    compare = live / first / "compare.json"
    if compare.exists() and not waiting:
        arms = read(compare).get("arms", {})
        for cid in pair:
            info = arms.get(cid, {})
            if not info.get("phases_complete") or info.get("b30", {}).get("usable") != 2:
                issues.append(f"{cid} comparison is incomplete")
    if not compare.exists() and not waiting:
        waiting.append("compare")
        latest = max((live / cid / "outcome.json").stat().st_mtime for cid in pair)
        if now - latest >= 180:
            issues.append("both outcomes present, comparison missing")
    if retrieval:
        folders = [root/"detection-1214"/"chains"/cid for cid in CHAINS]
        done = sum((d/"score.json").is_file() for d in folders)
        for folder in folders:
            score = folder/"score.json"
            if score.exists() and read(score)["arms"]["retrieval"]["incomplete"]:
                issues.append(f"{folder.name} incomplete Retrieval")
        messages.append(f"Retrieval={done}/{len(folders)}")
        if done < len(folders):
            waiting.append("Retrieval")
            log = logs / "detection-1214.log"
            files = [log] + [p for d in folders for p in d.glob("sv-retrieval-step-*.json")]
            latest = max((p.stat().st_mtime for p in files if p.exists()), default=0)
            if now - latest >= stale or (log.exists() and "FAILED" in log.read_text()[-2000:]):
                issues.append("inspect Retrieval progress")
    return ("attention" if issues else "waiting" if waiting else "finished"), messages + issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", nargs=2, default=["battle03s", "battle03c"])
    parser.add_argument("--live-only", action="store_true")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--stale-min", type=int, default=45)
    args = parser.parse_args()
    previous = None
    while True:
        now = datetime.now(timezone.utc)
        try:
            result = state(Path("data"), args.pair, now.timestamp(), args.stale_min*60, not args.live_only)
        except (FileNotFoundError, ValueError):
            if args.once:
                raise
            time.sleep(2)
            continue
        if result != previous:
            print(now.isoformat(timespec="seconds"), result[0], *result[1], flush=True)
            previous = result
        if result[0] != "waiting" or args.once:
            return
        if not gate.run_allowed():
            print("Run gate closed. Review remaining work without new requests.", flush=True)
            return
        time.sleep(15)


if __name__ == "__main__":
    main()
