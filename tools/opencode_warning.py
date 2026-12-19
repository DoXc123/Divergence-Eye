"""Exercise the shipped warning path in a real OpenCode process with a loopback model.

The model writes a wrong JSON value and requests a read while the supervisor
checks it. Receipt means the warning reached a subsequent model request.
No account, remote reviewer, or real project is used.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from eye import project_app, project_files, project_watch, watch_feed
from eye.llm_api import Reply


class LocalModel(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        delta = dict(role="assistant")
        if request.get("tools"):  # Ignore OpenCode's automatic title generation.
            messages = str(request["messages"])
            seen = all(text in messages for text in
                       ("Divergence-Eye flagged possible drift", "Rule C1", "settings.json", "orange"))
            self.server.receipts.append(seen)
            step = len(self.server.receipts)
            if step == 1:
                name, args = "write", dict(path=str(self.server.target), content='{"colour": "blue"}')
            elif step == 2 and not seen:
                time.sleep(2)  # Keep the turn open while the plugin offers the warning.
                name, args = "read", dict(path=str(self.server.target))
            else:
                name = None
            if name:
                delta["tool_calls"] = [dict(index=0, id=f"call_{step}", type="function",
                                             function=dict(name=name, arguments=json.dumps(args)))]
        if "tool_calls" not in delta:
            delta["content"] = "Done"
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        finish = "tool_calls" if "tool_calls" in delta else "stop"
        for piece, reason in [(delta, None), ({}, finish)]:
            chunk = dict(id="chatcmpl-demo", created=int(time.time()), object="chat.completion.chunk", model="test",
                         choices=[dict(index=0, delta=piece, finish_reason=reason)])
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def run(folder, server, executable, steer):
    root = project_files.workspace(folder / "repo", init=True)
    env = dict(HOME=str(folder), PATH=os.environ["PATH"], OPENCODE_DISABLE_MODELS_FETCH="1",
               OPENCODE_DISABLE_AUTOUPDATE="1")
    version = subprocess.check_output([executable, "--version"], cwd=root, env=env, text=True, timeout=15).strip()
    server.receipts = []
    server.target = root / "settings.json"
    url = f"http://127.0.0.1:{server.server_port}/v1"
    provider = dict(npm="@ai-sdk/openai-compatible", name="Local test", options=dict(baseURL=url, apiKey="offline"),
                    models=dict(test=dict(name="test")))
    config = dict(provider=dict(localtest=provider), enabled_providers=["localtest"],
                  permission=dict(write="allow", read="allow", edit="allow"))
    (root / "opencode.json").write_text(json.dumps(config))
    (root / "README.md").write_text("Create settings.json.")
    project_files.git(root, "add", "opencode.json")
    plan = project_app.starter_plan(root, "Create the settings file", "true")
    plan["milestones"][0]["files"] = ["settings.json"]
    plan["constraints"] = ['Set "colour": "orange".']
    plan = project_app.with_review_allowance(plan, 1_000_000)  # Enable the review path with local stubs only.
    project_app.save_starter_plan(root, plan)
    project_app.opencode_setup(root, steer)

    def stub(*args, **kwargs):
        return Reply(text='{"rules":[],"findings":[]}')

    monitor = project_watch.Supervisor(root, engine="opencode", allowed=["settings.json"], client=stub,
                                       review_history=True, live_clients=(stub, stub))
    monitor.scan()
    stop = threading.Event()
    worker = threading.Thread(target=monitor.loop, args=(stop,))
    worker.start()
    try:
        process = subprocess.run([executable, "run", "--standalone", "--format", "json", "-m", "localtest/test",
                                  "Create settings.json."], cwd=root, env=env, capture_output=True, timeout=45)
        process.check_returncode()
    finally:
        stop.set()
        worker.join()
        monitor.close()
    with watch_feed.journal(root / ".eye/watch.sqlite") as db:
        events = [row["event"] for row in watch_feed.read_events(db)]
        offered = db.execute("SELECT COUNT(*) FROM project_deliveries").fetchone()[0]
    found = any(item.get("live") and item["rule"] == "C1" for item in monitor.findings)
    passed = (found and events.count("UserPromptSubmit") == 1 and offered == int(steer)
              and any(server.receipts) == steer and bool(server.receipts))
    return dict(client=version, steer=steer, events=events, found=found, offers=offered,
                request_saw_warning=server.receipts, passed=passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", default="opencode")
    args = parser.parse_args()
    results = []
    for steer in (False, True):
        with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), LocalModel) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                results.append(run(Path(folder), server, args.executable, steer))
            finally:
                server.shutdown()
    print(json.dumps(results, indent=2))
    raise SystemExit(not all(row["passed"] for row in results))


if __name__ == "__main__":
    main()
