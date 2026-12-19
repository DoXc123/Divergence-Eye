"""Exercise the real loopback server and a disposable, offline supervisor."""
from contextlib import redirect_stdout
import http.client
import io
import json
import os
import signal
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
from urllib.parse import urlsplit

from eye import mission, project_advice, project_app, project_board, project_device, project_repair, project_watch
from tests.test_repair import RepairFixture


class Companion(RepairFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ, XDG_STATE_HOME=str(self.root.parent / "state")))
        self.run_id = self.enterContext(project_app.local_supervisor(self.root))
        self.watch = project_watch.Supervisor(self.root, run=self.run_id, engine="claude-code")
        self.addCleanup(self.watch.close)
        self.watch.steering = True
        self.watch.scan()
        self.board = project_board.Board(self.root, "claude-code", None)
        with redirect_stdout(io.StringIO()):
            url = urlsplit(self.enterContext(project_board.serving(self.board, open=False)))
        self.origin, self.owner, self.port = "http://" + url.netloc, url.fragment, url.port
        self.token = ""

    def post(self, path, status=200, *, headers=None, **data):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("POST", path, json.dumps(data), {
                "Origin": self.origin, "Content-Type": "application/json",
                "X-Eye-Device": self.token, **(headers or {})})
            response = conn.getresponse()
            result = json.loads(response.read())
            self.assertEqual(response.status, status, result.get("error"))
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return result
        finally:
            conn.close()

    def owner_action(self, operation, mode="view"):
        return self.post("/api/device", headers={"X-Eye-Token": self.owner}, project=str(self.root),
                         operation=operation, mode=mode, run=self.run_id)

    def pair(self, mode="view"):
        code = self.owner_action("issue", mode)["pair_code"]
        self.token = self.post("/device/pair", code=code)["token"]
        self.post("/device/pair", 403, code=code)
        return self.post("/device/state")

    def test_view_only_and_owner_revocation(self):
        self.post("/api/device", 403, operation="issue")
        state = self.pair()
        self.assertEqual(state["access"]["mode"], "view")
        self.assertEqual(state["findings"][0]["id"], "F-test")
        for secret in [self.owner, self.token, str(self.root), '"quote"', '"events"', '"settings"']:
            self.assertNotIn(secret, json.dumps(state))
        for headers in [{"Origin": "https://example.org"}, {"Host": "example.org"}]:
            self.post("/device/state", 403, headers=headers)
        self.post("/api/settings", 403, headers={"X-Eye-Token": self.token})
        for action in ("check", "repair", "stop"):
            self.post("/device/" + action, 403, confirmed=True)
        self.owner_action("revoke")
        self.post("/device/state", 403)

    def test_expiry_retry_budget_and_disconnect(self):
        code = self.owner_action("issue")["pair_code"]
        for _ in range(project_device.ATTEMPTS):
            self.post("/device/pair", 403, code="wrong")
        self.post("/device/pair", 403, code=code)
        code = self.owner_action("issue")["pair_code"]
        self.board.device.deadline = 0
        self.post("/device/pair", 403, code=code)
        self.pair()
        self.board.device.deadline = 0
        self.post("/device/state", 403)
        self.pair()
        self.post("/device/disconnect")
        self.post("/device/state", 403)

    def test_interrupt_requires_confirmation_and_exact_supervisor(self):
        self.pair("control")
        with patch.object(project_app, "supervisor_command", return_value=False) as matches, patch("os.kill") as kill:
            self.post("/device/stop", 409)
            self.post("/device/stop", 409, confirmed=True)
            kill.assert_not_called()
            matches.return_value = True
            self.post("/device/stop", confirmed=True)
            kill.assert_called_once_with(os.getpid(), signal.SIGINT)
        self.post("/device/state", 403)

    def test_replacement_session_revokes_the_token(self):
        self.pair("control")
        self.watch.run = "f" * 32
        self.watch.scan()
        self.post("/device/stop", 403, confirmed=True)
        self.assertIsNone(self.board.device.token)

    def target(self):
        state = self.pair("control")
        row = state["findings"][0]
        return dict(id=row["id"], evidence=row["evidence"], candidate=state["candidate"],
                    revision=state["revision"], confirmed=True)

    def test_repair_rejects_stale_or_replaced_evidence(self):
        target = self.target()
        for key in ("confirmed", "revision", "candidate", "evidence", "id"):
            self.post("/device/repair", 409, **{**target, key: "wrong"})
        self.save(dict(self.finding, message="Changed"))
        self.post("/device/repair", 409, **target)
        self.save(self.finding)
        (self.root / "keep.txt").write_text("different")
        self.post("/device/repair", 409, **target)

    def test_scoped_delivery_and_verification(self):
        target = self.target()
        self.post("/device/check", 409, **target)
        rid = self.post("/device/repair", **target)["id"]
        self.assertEqual(self.post("/device/repair", **target)["id"], rid)
        with mission.project(self.root) as project:
            self.assertIsNone(project_repair.pending(project, run="other"))
            self.assertIsNone(project_repair.pending(project))
            self.assertIsNone(project_repair.pending(project, run=self.run_id, dismissed=["F-test"]))
            self.assertEqual(project_repair.pending(project, run=self.run_id)["id"], rid)
        brief = project_advice.take(self.root, self.root / ".eye/watch.sqlite", "fixture")
        self.assertIn("The invoice was deleted.", brief)
        target.update(id=rid)
        self.post("/device/check", **target)
        row = self.post("/device/state")["repairs"][0]
        self.assertTrue(row["passed"])
        self.assertFalse(row["verified"])
        (self.root / "keep.txt").write_text("restored invoice")
        self.watch.scan()
        self.post("/device/check", 409, **target)
        target.update(candidate=self.post("/device/state")["candidate"])
        self.post("/device/check", **target)
        self.assertTrue(self.post("/device/state")["repairs"][0]["verified"])
        (self.root / "keep.txt").write_text("another change")
        self.assertFalse(self.post("/device/state")["repairs"][0]["verified"])

    def test_reconnect_preserves_repair_and_can_revoke_during_check(self):
        target = self.target()
        target["id"] = self.post("/device/repair", **target)["id"]
        self.post("/device/check", 409, **target)
        self.post("/device/disconnect")
        (self.root / "keep.txt").write_text("fixed")
        self.watch.scan()
        state = self.pair("control")
        target.update(candidate=state["candidate"])
        self.assertTrue(state["repairs"][0]["can_check"])
        started, release = Event(), Event()

        def run(*args):
            started.set()
            self.assertTrue(release.wait(5))
            return dict(id=target["id"], state="checked")

        with patch.object(project_repair, "check", side_effect=run), ThreadPoolExecutor(1) as pool:
            result = pool.submit(self.post, "/device/check", 403, **target)
            try:
                self.assertTrue(started.wait(5))
                self.post("/device/check", 409, **target)
                self.owner_action("revoke")
            finally:
                release.set()
            result.result()
        self.post("/device/state", 403)
