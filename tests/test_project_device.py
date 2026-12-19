"""Exercise the real loopback server and a disposable, offline supervisor."""
from contextlib import redirect_stdout
from argparse import ArgumentTypeError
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

    def owner_action(self, operation, mode="view", status=200, **extra):
        return self.post("/api/device", status, headers={"X-Eye-Token": self.owner}, project=str(self.root),
                         operation=operation, mode=mode, run=self.run_id, **extra)

    def pair(self, mode="view"):
        code = self.owner_action("issue", mode)["pair_code"]
        self.token = self.post("/device/pair", code=code)["token"]
        self.post("/device/pair", 403, code=code)
        return self.post("/device/state")

    def test_explicit_port_is_loopback_only_and_does_not_fall_back(self):
        for value in ("0", "80", "65536"):
            with self.assertRaises(ArgumentTypeError):
                project_app.cockpit_port(value)
        board = project_board.Board(None, "codex", None)
        with self.assertRaises(OSError), project_board.serving(board, open=False, port=self.port):
            self.fail("An occupied port must fail")
        with redirect_stdout(io.StringIO()), project_board.serving(board, open=False) as address:
            origin = urlsplit(address)
            self.assertEqual(origin.hostname, "127.0.0.1")
        with redirect_stdout(io.StringIO()), project_board.serving(board, open=False, port=origin.port) as second:
            self.assertEqual(urlsplit(second).netloc, origin.netloc)
            self.assertNotEqual(urlsplit(second).fragment, origin.fragment)

    def test_alert_pairing_id_is_never_an_access_token(self):
        first = self.pair()["access"]["pairing"]
        self.assertEqual(first, self.board.snapshot()["device"]["pairing"])
        self.post("/device/state", 403, headers={"X-Eye-Device": first})
        self.post("/device/disconnect")
        self.assertNotIn("pairing", self.board.snapshot()["device"])
        second = self.pair()["access"]["pairing"]
        self.assertNotEqual(first, second)
        self.board.device.deadline = 0
        self.assertNotIn("pairing", self.board.snapshot()["device"])

    def test_phrase_with_control_requires_the_same_live_run(self):
        key = self.compare("control")
        self.owner_action("approve", "control", invitation=key)
        path = project_app.lock_path()
        path.write_text(path.read_text().replace(self.run_id, "new"))
        self.assertNotIn("pairing", self.board.snapshot()["device"])
        self.post("/device/claim", 403)
        self.assertEqual(self.board.device.state, "off")

    def test_connection_probe_only_reports_availability(self):
        self.assertEqual(self.post("/device/probe"), dict(ready=True, invited=False))
        self.post("/device/probe", 403, headers={"Origin": "https://example.org"})
        with patch.object(project_app, "active_workspace", return_value=None):
            self.assertEqual(self.post("/device/probe"), dict(ready=False, invited=False))

    def compare(self, mode="view"):
        self.owner_action("invite", mode)
        self.assertEqual(self.post("/device/probe"), dict(ready=True, invited=True))
        request = self.post("/device/compare", mode="control")
        self.assertEqual(set(request), {"phrase", "claim"})
        self.token = request["claim"]
        device = self.board.snapshot()["device"]
        self.assertNotIn(self.token, json.dumps(device))
        self.assertEqual(request["phrase"], device["phrase"])
        self.assertEqual(len(request["phrase"].split()), 3)
        return device["invitation"]

    def test_phrase_requires_matching_desktop_decision_and_one_time_claim(self):
        self.post("/device/compare", 403)
        key = self.compare()
        self.post("/device/compare", 403)
        self.post("/device/pair", 403, code=self.board.device.phrase)
        for action in ("state", "stop", "repair", "disconnect"):
            self.post("/device/" + action, 403, confirmed=True)
        self.post("/api/device", 403, operation="approve", invitation=key)
        self.owner_action("approve", "control", 400, invitation=key)
        self.assertEqual(self.post("/device/claim"), dict(pending=True))
        self.owner_action("approve", invitation=key)
        self.post("/device/state", 403)
        token = self.post("/device/claim")["token"]
        self.post("/device/claim", 403)
        self.post("/device/state", 403)
        self.token = token
        self.assertEqual(self.post("/device/state")["access"]["mode"], "view")
        self.post("/device/stop", 403, confirmed=True)
        self.owner_action("invite", status=400)

    def test_rejection_replacement_and_expiry(self):
        key = self.compare()
        self.owner_action("reject", invitation=key)
        self.post("/device/claim", 403)
        other = self.compare()
        self.owner_action("approve", status=400, invitation=key)
        self.owner_action("approve", invitation=other)
        self.board.device.deadline = 0
        self.post("/device/claim", 403)
        self.compare()
        for _ in range(project_device.ATTEMPTS):
            self.post("/device/claim", 403, headers={"X-Eye-Device": "incorrect"})
        self.post("/device/claim", 403)
        self.assertEqual(self.board.device.state, "off")

    def test_lock_run_changes_before_monitor_refresh(self):
        self.pair("control")
        path = project_app.lock_path()
        path.write_text(path.read_text().replace(self.run_id, "new"))
        self.post("/device/state", 403)
        self.assertFalse(self.post("/device/probe")["ready"])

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
