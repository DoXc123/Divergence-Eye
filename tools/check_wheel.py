"""Smoke-test an installed eye command outside the source tree without a client or credentials."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.parse import unquote, urlsplit


def check(command, folder):
    env = dict(HOME=str(folder), PATH=os.defpath, XDG_STATE_HOME=str(folder / "state"))
    project = folder / "sample"
    subprocess.run(["git", "init", "-q", project], env=env, check=True)
    (project / "value.py").write_text("value = 1\n")

    def eye(*args):
        return subprocess.check_output([command, *args], cwd=project, env=env, text=True, timeout=60).strip()

    print(eye("verify"))
    for args in (("demo",), ("audit", "--example")):
        viewer = Path(unquote(urlsplit(eye(*args, "--no-open")).path))
        assert viewer.is_file() and viewer.name == "cockpit.html"
        install = viewer.parents[1]
        assert install.name == "divergence_eye"
        for name in ("plugins/.agents/plugins/marketplace.json", "plugins/claude-code/.claude-plugin/plugin.json",
                     "plugins/codex/.codex-plugin/plugin.json", "plugins/opencode/divergence-eye.js", "bin/eye"):
            assert (install / name).is_file(), name
        for name in (".eye", "db", "viewer/data"):
            assert not (install / name).exists(), name

    with subprocess.Popen([command, "open", "--no-client", "--no-browser", "--goal", "Keep value at 1",
                           "--check", "true"], cwd=project, env=env) as process:
        try:
            status = project / ".eye/status.json"
            deadline = time.monotonic() + 15
            while not status.exists() and time.monotonic() < deadline and process.poll() is None:
                time.sleep(0.1)
            saved = json.loads(status.read_text())
            assert saved["health"] == "Watching" and not saved["remote"] and saved["client"] is None
            assert "Watching" in eye("status")
            assert "Closed" in eye("stop")
            process.wait(timeout=10)
        finally:
            if process.poll() is None:
                process.terminate()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as name:
        check(Path(sys.argv[1]).absolute(), Path(name))
