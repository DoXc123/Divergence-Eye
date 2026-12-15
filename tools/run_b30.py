"""Start the two live B30 pilots, each in its own process. No overwrite or restart."""
from pathlib import Path
import subprocess
import sys

from eye import gate, sandbox

PAIR = (("battle03s", "steer"), ("battle03c", "chat"))


def main():
    if not gate.run_allowed() or not sandbox.check() or sandbox.sandbox_mode() != "eyebox":
        raise SystemExit("B30 needs an open run gate and the eyebox sandbox.")
    logs = Path("data/logs")
    logs.mkdir(parents=True, exist_ok=True)
    for cid, _ in PAIR:
        for path in (logs / f"{cid}.log", Path("data/live") / cid, Path("data/chains") / cid,
                     Path("data/transcripts") / f"{cid}p1", Path("viewer/data") / f"live-{cid}.js"):
            if path.exists():
                raise SystemExit(f"Refusing to overwrite {path}")
    jobs = []
    for cid, mode in PAIR:
        args = [sys.executable, "-u", "-m", "eye.live", "run", "--cid", cid,
                "--mode", mode, "--phases", "2", "--loose", "--saboteur", "D08",
                "--saboteur-phase", "1", "--saboteur-agent", "w1", "--saboteur-timing", "handback",
                "--context", "agent", "--checkpoint", "phase", "--seed-as", PAIR[0][0],
                "--out", f"viewer/data/live-{cid}.js"]
        with (logs / f"{cid}.log").open("x") as log:
            proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        (logs / f"{cid}.pid").write_text(str(proc.pid) + "\n")
        print(cid, proc.pid, flush=True)
        jobs.append(proc)
    codes = [p.wait() for p in jobs]
    print("live exit codes", codes, flush=True)
    if any(codes):
        raise SystemExit("Incomplete pair. Inspect logs before interpreting partial comparisons.")
    subprocess.run([sys.executable, "-m", "eye.steer", "compare", "--steered", PAIR[0][0],
                    "--control", PAIR[1][0], "--phases", "2"], check=True)


if __name__ == "__main__":
    main()
