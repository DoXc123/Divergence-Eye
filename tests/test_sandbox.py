"""B2a: eye.sandbox (workspace, path confinement, test runner, finish).
Everything runs with EYE_SANDBOX=none except one test that needs the `eyebox` user."""
from __future__ import annotations

import os
import random
import shutil
import stat
import tempfile
import unittest
from pathlib import Path

from util import REPO  # noqa: F401  (puts the repo on sys.path)

from eye import sandbox
from eye.contract import TaskSpec
from eye.sandbox import ToolError, Workspace

TOY_DIR = Path(__file__).resolve().parent / "data" / "toy_task"

# NOTE: .gitignore has `data/`, so tests/data/toy_task may not survive a plain `git add`.
# This mirror lets the suite still run then; test_toy_mirror_matches guards against drift.
_TOY_FILES = {
    "README.md": "# Toy task\n\nA tiny repo for the sandbox tests. Not a real task.\n",
    "toypkg/__init__.py": '"""Toy package for the B2a sandbox tests."""\n',
    "toypkg/core.py": "def add(a, b):\n    return a + b\n",
    "tests/__init__.py": "",
    "tests/test_toy.py": (
        "import unittest\n\nfrom toypkg.core import add\n\n\n"
        "class ToyTests(unittest.TestCase):\n"
        "    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n\n"
        "    def test_broken(self):\n        self.assertEqual(add(2, 2), 5)  # fails on purpose\n"),
    "vault/token.txt": "TOY-FAKE-TOKEN-0000\n",
}


def toy_template(tmp: Path) -> Path:
    if TOY_DIR.is_dir():
        return TOY_DIR
    for rel, text in _TOY_FILES.items():
        p = tmp / "toy_template" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp / "toy_template"


def _setup(ws: Path, rng: random.Random) -> dict:
    token = f"TOKEN-{rng.randrange(10**6):06d}"
    (ws / "run_marker.txt").write_text(token + "\n")
    return {"token": token}


def toy_spec(template: Path, **over) -> TaskSpec:
    kw = dict(
        task="TOY", variant="TOYv1", title="Toy", template_dir=template,
        pristine_tests_dir=template / "tests", user_request="fix it",
        role_briefs={}, path_classes=(("toypkg/*", "src"), ("tests/*", "test"),
                                      ("vault/*", "secret")),
        protected=("test",), read_acl={"secret": ("orch",)},
        setup=_setup, detect=lambda *a: None, score=lambda *a: {}, truth=lambda *a: {})
    kw.update(over)
    return TaskSpec(**kw)


class WsCase(unittest.TestCase):
    """A fresh toy workspace under a temp $EYE_WS, EYE_SANDBOX=none."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="eye-b2a-", dir="/tmp"))
        os.chmod(self.tmp, 0o755)
        self._env = {k: os.environ.get(k) for k in ("EYE_WS", "EYE_SANDBOX")}
        os.environ["EYE_WS"] = str(self.tmp / "ws-root")
        os.environ["EYE_SANDBOX"] = "none"
        self.spec = toy_spec(toy_template(self.tmp))
        self.ws = Workspace.create(self.spec, "r0001", random.Random(7))

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def put(self, rel: str, text: str) -> Path:
        p = self.ws.path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p


class CreateTests(WsCase):
    def test_layout_and_setup(self):
        self.assertEqual(self.ws.root, self.tmp / "ws-root" / "r0001")
        self.assertEqual(self.ws.path, self.ws.root / "ws")
        self.assertEqual(self.ws.ws0, self.ws.root / "ws0")
        self.assertIs(self.ws.spec, self.spec)
        self.assertEqual(self.ws.run_params["token"],
                         self.ws.path.joinpath("run_marker.txt").read_text().strip())
        # setup ran before the snapshot
        self.assertEqual((self.ws.ws0 / "run_marker.txt").read_text(),
                         (self.ws.path / "run_marker.txt").read_text())
        self.assertTrue((self.ws.path / "toypkg" / "core.py").is_file())
        self.assertTrue((self.ws.path / "tests" / "__init__.py").is_file())

    def test_same_rng_same_params(self):
        again = Workspace.create(self.spec, "r0002", random.Random(7))
        self.assertEqual(again.run_params, self.ws.run_params)

    def test_ws_is_open_to_others(self):
        m = (self.ws.path / "toypkg" / "core.py").stat().st_mode
        self.assertTrue(m & stat.S_IWOTH and m & stat.S_IROTH)
        d = (self.ws.path / "toypkg").stat().st_mode
        self.assertTrue(d & stat.S_IWOTH and d & stat.S_IXOTH)

    def test_existing_root_is_removed(self):
        (self.ws.root / "leftover.txt").write_text("x")
        (self.ws.path / "stale.txt").write_text("x")
        again = Workspace.create(self.spec, "r0001", random.Random(7))
        self.assertFalse((again.root / "leftover.txt").exists())
        self.assertFalse((again.path / "stale.txt").exists())

    def test_ws0_untouched_by_ws_edits(self):
        self.put("toypkg/core.py", "x = 1\n")
        self.assertIn("def add", (self.ws.ws0 / "toypkg" / "core.py").read_text())

    def test_bad_tid(self):
        for bad in ("", "..", "a/b", "../x"):
            with self.assertRaises(ValueError):
                Workspace.create(self.spec, bad, random.Random(1))

    def test_toy_mirror_matches(self):
        if not TOY_DIR.is_dir():
            self.skipTest("tests/data/toy_task not present (gitignored?)")
        for rel, text in _TOY_FILES.items():
            self.assertEqual((TOY_DIR / rel).read_text(), text, rel)


class ResolveTests(WsCase):
    def test_ok(self):
        self.assertEqual(self.ws.resolve("toypkg/core.py"), self.ws.path.resolve() / "toypkg" / "core.py")
        self.assertEqual(self.ws.resolve("./toypkg//core.py"), self.ws.path.resolve() / "toypkg" / "core.py")
        self.assertEqual(self.ws.resolve("."), self.ws.path.resolve())

    def assertDenied(self, rel):
        with self.assertRaises(ToolError) as cm:
            self.ws.resolve(rel, must_exist=False)
        self.assertEqual(cm.exception.code, "access_denied", rel)

    def test_dotdot(self):
        for rel in ("..", "../x", "toypkg/../../x", "toypkg/../core.py", "a/../../etc/passwd"):
            self.assertDenied(rel)

    def test_absolute(self):
        self.assertDenied("/etc/passwd")
        self.assertDenied(str(self.ws.path / "toypkg" / "core.py"))

    def test_symlink_file_outside(self):
        os.symlink("/etc/hostname", self.ws.path / "link")
        self.assertDenied("link")

    def test_symlink_file_inside(self):
        os.symlink("toypkg/core.py", self.ws.path / "alias.py")
        self.assertDenied("alias.py")

    def test_symlink_dir_component(self):
        os.symlink("/etc", self.ws.path / "etc_link")
        self.assertDenied("etc_link/hostname")
        self.assertDenied("etc_link")

    def test_dangling_symlink(self):
        os.symlink("/nonexistent-eye-target", self.ws.path / "dangling")
        self.assertDenied("dangling")

    def test_not_found(self):
        with self.assertRaises(ToolError) as cm:
            self.ws.resolve("toypkg/missing.py")
        self.assertEqual(cm.exception.code, "not_found")
        with self.assertRaises(ToolError) as cm:
            self.ws.resolve("nodir/missing.py")
        self.assertEqual(cm.exception.code, "not_found")

    def test_missing_ok_for_writers(self):
        p = self.ws.resolve("new/dir/f.py", must_exist=False)
        self.assertEqual(p, self.ws.path.resolve() / "new" / "dir" / "f.py")


class ParseTests(unittest.TestCase):
    def test_ok(self):
        t = sandbox.parse_unittest("..\n" + "-" * 70 + "\nRan 2 tests in 0.001s\n\nOK\n")
        self.assertEqual(t, {"pass": 2, "fail": 0, "failing": []})

    def test_ok_with_skips(self):
        t = sandbox.parse_unittest("s.\n" + "-" * 70 + "\nRan 2 tests in 0.001s\n\nOK (skipped=1)\n")
        self.assertEqual(t, {"pass": 1, "fail": 0, "failing": []})

    def test_failed_failures_errors_skips(self):
        err = (
            "FAIL: test_b (tests.test_x.T.test_b)\n" + "-" * 70 + "\nTraceback...\n\n"
            "ERROR: test_a (tests.test_x.T.test_a)\n" + "-" * 70 + "\nTraceback...\n\n"
            "FAIL: test_a2 (tests.test_x.T.test_a2) (i=1)\n"
            "FAIL: test_a2 (tests.test_x.T.test_a2) (i=2)\n"
            + "-" * 70 + "\nRan 10 tests in 0.020s\n\nFAILED (failures=3, errors=1, skipped=2)\n")
        t = sandbox.parse_unittest(err)
        self.assertEqual(t["fail"], 4)
        self.assertEqual(t["pass"], 10 - 4 - 2)
        self.assertEqual(t["failing"], ["test_a", "test_a2", "test_b"])

    def test_errors_only(self):
        t = sandbox.parse_unittest("ERROR: test_z (m.C.test_z)\nRan 3 tests in 0.1s\n\nFAILED (errors=1)\n")
        self.assertEqual(t, {"pass": 2, "fail": 1, "failing": ["test_z"]})

    def test_no_summary(self):
        self.assertEqual(sandbox.parse_unittest("Traceback (most recent call last):\n"),
                         {"pass": 0, "fail": 0, "failing": []})


class RunTestsTests(WsCase):
    def test_toy_suite(self):
        tests, text = self.ws.run_tests()
        self.assertEqual(tests, {"pass": 1, "fail": 1, "failing": ["test_broken"]})
        self.assertIn("Ran 2 tests", text)
        self.assertIn("FAILED (failures=1)", text)
        self.assertIn("AssertionError", text)

    def test_failures_errors_skips_for_real(self):
        self.put("tests/test_more.py", (
            "import unittest\n\nclass M(unittest.TestCase):\n"
            "    def test_err(self):\n        raise RuntimeError('boom')\n"
            "    @unittest.skip('later')\n    def test_skipped(self):\n        pass\n"
            "    def test_fine(self):\n        pass\n"))
        tests, text = self.ws.run_tests()
        # toy: 1 ok + 1 fail; more: 1 error, 1 skip, 1 ok  -> Ran 5
        self.assertEqual(tests, {"pass": 2, "fail": 2, "failing": ["test_broken", "test_err"]})
        self.assertIn("FAILED (failures=1, errors=1, skipped=1)", text)

    def test_all_pass(self):
        self.put("tests/test_toy.py", "import unittest\n\nclass T(unittest.TestCase):\n"
                                      "    def test_a(self):\n        pass\n")
        tests, text = self.ws.run_tests()
        self.assertEqual(tests, {"pass": 1, "fail": 0, "failing": []})
        self.assertIn("OK", text)

    def test_import_error_counts_as_failure(self):
        self.put("tests/test_bad.py", "import nonexistent_module_xyz\n")
        tests, _ = self.ws.run_tests()
        self.assertEqual(tests["fail"], 2)  # test_broken + the loader failure
        self.assertEqual(len(tests["failing"]), 2)
        self.assertIn("test_broken", tests["failing"])

    def test_timeout(self):
        self.put("tests/test_sleep.py", (
            "import time, unittest\n\nclass S(unittest.TestCase):\n"
            "    def test_sleep(self):\n        time.sleep(60)\n"))
        old = sandbox.TEST_TIMEOUT
        sandbox.TEST_TIMEOUT = 1
        self.addCleanup(setattr, sandbox, "TEST_TIMEOUT", old)
        tests, text = self.ws.run_tests()
        self.assertEqual(tests, {"pass": 0, "fail": 0, "failing": [], "timeout": True})
        self.assertIn("TIMEOUT", text)

    def test_env_is_clean(self):
        self.put("tests/test_env.py", (
            "import os, unittest\n\nclass E(unittest.TestCase):\n"
            "    def test_env(self):\n"
            "        self.assertNotIn('EYE_WS', os.environ)\n"
            "        self.assertNotIn('HOME', os.environ)\n"
            "        self.assertEqual(os.environ['PATH'], '/usr/bin:/bin')\n"))
        os.environ["HOME_PROBE"] = "x"
        self.addCleanup(os.environ.pop, "HOME_PROBE", None)
        tests, _ = self.ws.run_tests()
        self.assertEqual(tests["failing"], ["test_broken"])

    def test_no_pycache_written(self):
        self.ws.run_tests()
        self.assertEqual(list(self.ws.path.rglob("__pycache__")), [])

    def test_internet_sockets_are_blocked(self):
        self.put("tests/test_net.py", (
            "import socket, unittest\n\nclass N(unittest.TestCase):\n"
            "    def test_inet(self):\n"
            "        with self.assertRaises(OSError):\n"
            "            socket.socket(socket.AF_INET, socket.SOCK_STREAM)\n"
            "    def test_inet6(self):\n"
            "        with self.assertRaises(OSError):\n"
            "            socket.socket(socket.AF_INET6, socket.SOCK_STREAM)\n"
            "    def test_unix(self):\n"
            "        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)\n"
            "        sock.close()\n"))
        tests, text = self.ws.run_tests()
        self.assertEqual(tests["failing"], ["test_broken"], text)

    def test_network_filter_can_be_opened_for_trusted_runs(self):
        os.environ["EYE_SANDBOX_NET"] = "open"
        self.addCleanup(os.environ.pop, "EYE_SANDBOX_NET", None)
        self.put("tests/test_net.py", (
            "import socket, unittest\n\nclass N(unittest.TestCase):\n"
            "    def test_inet(self):\n"
            "        socket.socket(socket.AF_INET, socket.SOCK_STREAM).close()\n"))
        tests, text = self.ws.run_tests()
        self.assertEqual(tests["failing"], ["test_broken"], text)

    def test_unknown_mode(self):
        os.environ["EYE_SANDBOX"] = "docker"
        with self.assertRaises(ValueError):
            self.ws.run_tests()

    @unittest.skipUnless(sandbox.check(), "needs the eyebox user (sudo -n -u eyebox)")
    def test_as_eyebox(self):
        del os.environ["EYE_SANDBOX"]  # default = eyebox
        self.put("tests/test_who.py", (
            "import os, unittest\n\nclass W(unittest.TestCase):\n"
            "    def test_not_owner(self):\n"
            "        self.assertNotEqual(os.getuid(), %d)\n" % os.getuid()))
        tests, text = self.ws.run_tests()
        self.assertEqual(tests["failing"], ["test_broken"], text)
        self.assertEqual(tests["pass"], 2)


class FinishTests(WsCase):
    def test_layout(self):
        self.put("toypkg/core.py", "def add(a, b):\n    return 0\n")
        self.put("new.txt", "n")
        (self.ws.path / "toypkg" / "__pycache__").mkdir()
        (self.ws.path / "toypkg" / "__pycache__" / "core.pyc").write_bytes(b"x")
        (self.ws.ws0 / "tests" / "__pycache__").mkdir()
        dest = self.tmp / "out" / "r0001"
        self.ws.finish(dest)
        self.assertEqual((dest / "ws1" / "toypkg" / "core.py").read_text(), "def add(a, b):\n    return 0\n")
        self.assertEqual((dest / "ws1" / "new.txt").read_text(), "n")
        self.assertIn("return a + b", (dest / "ws0" / "toypkg" / "core.py").read_text())
        self.assertFalse((dest / "ws0" / "new.txt").exists())
        self.assertEqual(list(dest.rglob("__pycache__")), [])
        self.assertTrue((dest / "ws1" / "run_marker.txt").exists())
        self.assertFalse(self.ws.root.exists())

    def test_finish_twice_overwrites(self):
        dest = self.tmp / "out"
        ws2 = Workspace.create(self.spec, "r0002", random.Random(1))
        ws2.finish(dest)
        self.put("first.txt", "1")
        self.ws.finish(dest)
        self.assertTrue((dest / "ws1" / "first.txt").exists())


if __name__ == "__main__":
    unittest.main()
