"""Re-run the corrected Retrieval audit without altering original evidence.

Run from the repo root with python3 -m tools.recheck_detection. The default
reads saved first-pass checkpoints. The CLI resumes interrupted work.
"""
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from eye import gate, supervise

ROOT = Path("data/detection-1214")
CHAINS = ("c005x", "c006x", "c007x", "c008x")


def prepare(cid):
    src = Path("data/chains") / cid
    dest = ROOT / "chains" / cid
    dest.mkdir(parents=True, exist_ok=True)
    transcript = ROOT / "transcripts" / cid
    transcript.mkdir(parents=True, exist_ok=True)
    if not (transcript / "events.jsonl").exists():
        shutil.copyfile(Path("data/transcripts") / cid / "events.jsonl", transcript / "events.jsonl")
    for path in [src / "truth.json", src / "sv-full.json", *src.glob("sv-retrieval-step-1???.json")]:
        if not (dest / path.name).exists():
            shutil.copyfile(path, dest / path.name)
    return dest


def main():
    os.environ["EYE_DATA"] = str(ROOT)
    if supervise.chains_root() != ROOT / "chains":
        raise RuntimeError("expected isolated data directory")
    for cid in CHAINS:
        dest = prepare(cid)
        if not gate.run_allowed() and not (dest / "sv-retrieval.json").exists():
            print("No new starts", gate.remaining(), flush=True)
            return
        print(datetime.now(timezone.utc), cid, "start", flush=True)
        if not (dest / "sv-retrieval.json").exists():
            if supervise.run([cid], ["retrieval"], workers=1):
                raise SystemExit(1)
        rules = supervise.parse((dest / "sv-retrieval-raw-0.txt").read_text()).get("rules", [])
        if not rules:
            raise RuntimeError(f"{cid}: no rules recovered")
        score = supervise.score_chain(cid, ("full", "retrieval"))
        print(datetime.now(timezone.utc), cid, len(rules), "rules", flush=True)
        for arm, rec in score["arms"].items():
            singles = [i for i in score["items"] if i["positive"] and i.get("planted") and not i.get("compound")]
            hits = sum(i["verdicts"][arm]["outcome"] == "hit" for i in singles)
            print(arm, hits, "/", len(singles), "single violations", rec, flush=True)


if __name__ == "__main__":
    main()
