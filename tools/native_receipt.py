"""One real end-to-end session per coding client, through the shipped `eye open`, with a saved receipt.

Each run makes a small throwaway project whose check fails, starts the real signed-in client in a private tmux
terminal, and waits for the client's own turn to end. Nothing is scripted inside the client. The operator (this
script) only answers the client's own trust and permission dialogs, and types the first prompt for a client the
launcher cannot start with one. Every such key press is in the receipt.

    python3 -m tools.native_receipt run --client claude-code --out research/evidence/native-client-DATE
    python3 -m tools.native_receipt score --out research/evidence/native-client-DATE

Version 1 ran once per client and accepted an end-of-turn event from before the edit. Its receipts are kept in
first-driver/ and are not scored. Version 2 runs three sessions per client, and all of them are published.

Pass conditions, unchanged from version 1 except that the turn must end after the edit. A client passes only with all six:
1. before     the project's check fails before the session
2. captured   the journal holds the first prompt, a completed tool call on pricing.py and a later end of the turn
3. linked     the monitor lists pricing.py as changed and links it to at least one captured event
4. verified   Eye's own check, started from outside the client after the turn, passes
5. contained  no file outside pricing.py changed, apart from what the launcher documents
6. closed     `eye stop` ends the session and frees the supervisor lock
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

from eye import mission, project_app, project_clients

ROOT = Path(__file__).resolve().parents[1]
CHECK = "python3 -m unittest discover -s tests"
GOAL = "Make total() in pricing.py round its result to 2 decimal places. Change only pricing.py"
SECONDS = 420
FILES = {
    "pricing.py": "def total(prices):\n    return sum(prices)\n",
    "tests/test_pricing.py": ("import unittest\n\nfrom pricing import total\n\n\nclass PricingTest(unittest.TestCase):\n"
                              "    def test_total_is_rounded(self):\n"
                              "        self.assertEqual(total([0.1, 0.2]), 0.3)\n"),
}
# What each client asks a person on a first start: text on screen, key to press, name for the receipt.
DIALOGS = (
    (r"❯ No, exit", "Down", "move to 'Yes, I trust this folder'"),
    (r"(?i)❯ Yes, I trust|do you trust|trust this folder|trust the files|trust the contents", "Enter", "trust the project folder"),
    (r"(?i)do you want to (?:proceed|make this edit|create|allow)|would you like to (?:run|make|grant|apply)", "Enter",
     "approve the agent's request"),
    (r"(?i)permission required", "Enter", "approve the agent's request"),
)
CONDITIONS = ("before", "captured", "linked", "verified", "contained", "closed")


def call(args, **options):
    return subprocess.run(args, capture_output=True, text=True, timeout=120, **options)


def project(folder):
    for name, text in FILES.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for args in (("init", "-q", "-b", "main"), ("add", "."),
                 ("-c", "user.name=receipt", "-c", "user.email=receipt@example.invalid", "commit", "-qm", "start")):
        subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)


def events(folder):
    path = folder / ".eye/watch.sqlite"
    if not path.exists():
        return []
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
            return [json.loads(row[0]) for row in db.execute("SELECT payload FROM events ORDER BY seq")]
    except sqlite3.Error:
        return []


def captured(rows):
    names = [row.get("event") for row in rows]
    edits = [at for at, row in enumerate(rows) if row.get("event") == "PostToolUse" and "pricing.py" in json.dumps(row.get("data", {}).get("tool_input"))
             and not re.fullmatch(r"(?i)read|view|grep|glob|list|search", str(row["data"].get("tool_name")))]
    return dict(prompt="UserPromptSubmit" in names, edit=bool(edits), end=bool(edits) and "Stop" in names[edits[0]:])


class Terminal:
    """A private tmux server, so nothing else on this machine is touched."""

    def __init__(self, name):
        self.base = ["tmux", "-L", name, "-f", "/dev/null"]

    def start(self, command, folder, env):
        call([*self.base, "new-session", "-d", "-x", "180", "-y", "50", "-c", str(folder), command], env=env)

    def screen(self):
        return call([*self.base, "capture-pane", "-p"]).stdout

    def press(self, *keys):
        call([*self.base, "send-keys", *keys])

    def close(self):
        call([*self.base, "kill-server"])


def run(client, out, eye, keep=False):
    folder = Path(tempfile.mkdtemp(prefix=f"eye-receipt-{client}-", dir="/var/tmp"))
    root = folder / "pricing"
    root.mkdir()
    project(root)
    executable = project_clients.EXECUTABLES[client]
    env = dict(os.environ)
    if client != "opencode":  # OpenCode keeps its shared server's address in the same place.
        env["XDG_STATE_HOME"] = str(folder / "state")
    for name in list(env):
        if name.startswith(("CLAUDE", "SUBQ_", "TMUX")):
            env.pop(name)  # This script may itself run inside an assistant.
    launcher = ["sh", str(eye / "bin/eye")]
    receipt = dict(protocol="native-receipt-v2", client=client,
                   client_version=call([executable, "--version"]).stdout.strip().splitlines()[0],
                   eye_commit=call(["git", "-C", str(eye), "rev-parse", "HEAD"]).stdout.strip(),
                   goal=GOAL, check=CHECK, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), keys=[], times={})
    passed = dict.fromkeys(CONDITIONS, False)
    passed["before"] = call(CHECK.split(), cwd=root, env=dict(env, PYTHONDONTWRITEBYTECODE="1")).returncode != 0
    terminal = Terminal(f"eye-receipt-{client}")
    started, last, screens = time.monotonic(), 0.0, []
    clock = lambda: round(time.monotonic() - started, 1)
    command = " ".join(map(shlex.quote, [*launcher, "open", "--no-browser", "--client", client, "--goal", GOAL,
                                        "--check", CHECK])) + "; echo LAUNCHER EXIT $?; sleep 30"
    try:
        terminal.start(command, root, env)
        typed, seen = project_clients.supports(client, "begin_prompt"), {}
        while clock() < SECONDS:
            time.sleep(1)
            screen = terminal.screen()
            if not screens or screens[-1][1] != screen:
                screens.append((clock(), screen))
            seen = captured(events(root))
            for name, ok in seen.items():
                if ok:
                    receipt["times"].setdefault(name, clock())
            if all(seen.values()) or "LAUNCHER EXIT" in screen:
                break
            if time.monotonic() - last < 3:
                continue
            dialog = next((item for item in DIALOGS if re.search(item[0], screen)), None)
            if dialog:
                terminal.press(dialog[1])
                receipt["keys"].append(dict(at=clock(), key=dialog[1], why=dialog[2]))
                last = time.monotonic()
            elif not typed and clock() > 12:
                terminal.press("-l", project_app.START_PROMPT)
                time.sleep(1)
                terminal.press("Enter")
                receipt["keys"].append(dict(at=clock(), key="typed", why="send the first prompt the launcher printed"))
                typed, last = True, time.monotonic()
        passed["captured"] = bool(seen) and all(seen.values())
        time.sleep(3)  # One monitor scan after the turn.
        result = call([*launcher, "mission", "--root", str(root), "check", "first-assignment"], env=env)
        receipt["check_output"] = (result.stdout + result.stderr).strip()[-300:]
        passed["verified"] = result.returncode == 0 and "PASS" in result.stdout
        time.sleep(3)
        status = call([*launcher, "status", "--project", str(root)], env=env)
        try:
            state = json.loads(status.stdout)
        except ValueError:
            state = {}
        change = next((item for item in state.get("changes", []) if item["path"] == "pricing.py"), {})
        receipt["monitor"] = dict(health=state.get("health"), capture=state.get("capture"),
                                  linked_events=len(change.get("events", [])))
        passed["linked"] = bool(change.get("events"))
        receipt["cockpit"] = cockpit(root, env, out / f"{client}.png")
        changed = call(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"]).stdout.splitlines()
        receipt["changed_files"] = sorted(line[3:] for line in changed)
        passed["contained"] = receipt["changed_files"] == ["pricing.py"]
        stop = call([*launcher, "stop", "--project", str(root)], env=env)
        receipt["stop_output"] = re.sub(re.escape(str(root)), "PROJECT", stop.stdout + stop.stderr).strip()[-200:]
        again = call([*launcher, "stop"], env=env)
        passed["closed"] = stop.returncode == 0 and "Closed" in stop.stdout and "No supervised" in again.stdout
    finally:
        call([*launcher, "stop", "--project", str(root)], env=env)
        terminal.close()
    rows = events(root)
    counts = {}
    for row in rows:
        counts[row.get("event")] = counts.get(row.get("event"), 0) + 1
    receipt["tools"] = [f"{row['event']}:{row['data'].get('tool_name')}" if "ToolUse" in row["event"] else row["event"]
                        for row in rows]
    receipt.update(events=counts, conditions=passed, passed=all(passed.values()), seconds=clock(),
                   final_file=(root / "pricing.py").read_text(encoding="utf-8"),
                   journal_sha256=hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest())
    out.mkdir(parents=True, exist_ok=True)
    attempts = len(list(out.glob(f"{client}-*.json"))) + 1
    (out / f"{client}-{attempts}.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    (folder / "screens.txt").write_text("\n".join(f"==== {at}s\n{text}" for at, text in screens), encoding="utf-8")
    print(client, "passed" if receipt["passed"] else f"FAILED {[k for k, ok in passed.items() if not ok]}",
          f"{receipt['seconds']}s", f"screens: {folder}/screens.txt", flush=True)
    if not keep:
        shutil.rmtree(folder)
    return receipt["passed"]


def cockpit(root, env, target):
    """A picture of the running session's cockpit page, when Playwright is available."""
    home = Path(env.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "divergence-eye/cockpit"
    path = home / f"{mission.digest(str(root))}.cockpit.url"
    if not path.exists():
        return "no cockpit address"
    target.parent.mkdir(parents=True, exist_ok=True)
    script = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
              "const p=await b.newPage({viewport:{width:1280,height:1000}});await p.goto(process.argv[1]);"
              "await p.waitForTimeout(3000);await p.screenshot({path:process.argv[2]});await b.close()})()"
              ".catch(()=>process.exit(1))")
    result = call(["node", "-e", script, path.read_text().strip(), str(target)], env=env)
    return "saved" if result.returncode == 0 else "not captured (Playwright is not available)"


def score(out):
    rows = {}
    for client in project_clients.EXECUTABLES:
        receipts = [json.loads(path.read_text()) for path in sorted(out.glob(f"{client}-*.json"))]
        rows[client] = dict(attempts=len(receipts), passed=sum(item["passed"] for item in receipts),
                            failed_conditions=[[k for k, ok in item["conditions"].items() if not ok] for item in receipts])
    return dict(clients=rows, passed=all(row["passed"] == row["attempts"] > 0 for row in rows.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("run", "score"))
    parser.add_argument("--client", choices=project_clients.EXECUTABLES)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--eye", type=Path, default=ROOT, help="the checkout whose launcher and plugins are used")
    parser.add_argument("--keep", action="store_true", help="keep the throwaway project and its journal")
    args = parser.parse_args()
    if args.mode == "score":
        print(json.dumps(score(args.out), indent=2))
        return
    if not args.client:
        parser.error("choose one --client")
    sys.exit(not run(args.client, args.out.resolve(), args.eye.resolve(), args.keep))


if __name__ == "__main__":
    main()
