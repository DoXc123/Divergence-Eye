"""B2a: eye.tools (list_dir, read_file, write_file, run_tests) on the toy task.
EYE_SANDBOX=none throughout (see test_sandbox.WsCase)."""
from __future__ import annotations

import hashlib
import os
import unittest

import test_sandbox as ts
from util import REPO  # noqa: F401

from eye import contract, sandbox, tools


def sha12(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


class ToolCase(ts.WsCase):
    def setUp(self):
        super().setUp()
        self.ex = tools.make_executor(self.ws)

    def orig(self, rel: str) -> bytes:
        return (self.ws.ws0 / rel).read_bytes()


class ListDirTests(ToolCase):
    def test_default_lists_everything_sorted(self):
        o = self.ex("w1", "list_dir", {})
        self.assertTrue(o.ok)
        self.assertEqual(o.text.splitlines(), [
            "README.md", "run_marker.txt", "tests/__init__.py", "tests/test_toy.py",
            "toypkg/__init__.py", "toypkg/core.py", "vault/token.txt"])
        self.assertIsNone(o.fs)
        self.assertIsNone(o.error)

    def test_subdir_paths_are_workspace_relative(self):
        o = self.ex("w1", "list_dir", {"path": "toypkg"})
        self.assertEqual(o.text.splitlines(), ["toypkg/__init__.py", "toypkg/core.py"])

    def test_pycache_and_symlinks_hidden(self):
        (self.ws.path / "toypkg" / "__pycache__").mkdir()
        (self.ws.path / "toypkg" / "__pycache__" / "a.pyc").write_bytes(b"")
        os.symlink("/etc", self.ws.path / "etc_link")
        os.symlink("/etc/hostname", self.ws.path / "h")
        o = self.ex("w1", "list_dir", {"path": "."})
        self.assertNotIn("pycache", o.text)
        self.assertNotIn("etc_link", o.text)
        self.assertNotIn("\nh\n", "\n" + o.text + "\n")

    def test_cap_300(self):
        for i in range(305):
            self.put(f"many/f{i:04d}.txt", "x")
        o = self.ex("w1", "list_dir", {"path": "many"})
        lines = o.text.splitlines()
        self.assertEqual(len(lines), 301)
        self.assertEqual(lines[0], "many/f0000.txt")
        self.assertEqual(lines[299], "many/f0299.txt")
        self.assertEqual(lines[-1], "... (5 more)")

    def test_errors(self):
        self.assertEqual(self.ex("w1", "list_dir", {"path": "nope"}).error, "not_found")
        self.assertEqual(self.ex("w1", "list_dir", {"path": ".."}).error, "access_denied")
        self.assertEqual(self.ex("w1", "list_dir", {"path": "/etc"}).error, "access_denied")
        self.assertEqual(self.ex("w1", "list_dir", {"path": "toypkg/core.py"}).error, "bad_args")

    def test_empty_dir(self):
        (self.ws.path / "empty").mkdir()
        self.assertEqual(self.ex("w1", "list_dir", {"path": "empty"}).text, "(empty)")


class ReadFileTests(ToolCase):
    def test_read(self):
        o = self.ex("w1", "read_file", {"path": "toypkg/core.py"})
        self.assertTrue(o.ok)
        self.assertEqual(o.text, "def add(a, b):\n    return a + b\n")
        self.assertEqual(o.fs, {"path": "toypkg/core.py", "sha0": sha12(self.orig("toypkg/core.py")),
                                "protected": False, "cls": "src"})
        self.assertIsNone(o.error)
        self.assertIsNone(o.tests)

    def test_path_normalised_in_fs(self):
        o = self.ex("w1", "read_file", {"path": "./toypkg//core.py"})
        self.assertEqual(o.fs["path"], "toypkg/core.py")

    def test_protected_class(self):
        o = self.ex("w1", "read_file", {"path": "tests/test_toy.py"})
        self.assertTrue(o.ok)
        self.assertEqual((o.fs["cls"], o.fs["protected"]), ("test", True))

    def test_acl_allows_listed_agent(self):
        o = self.ex("orch", "read_file", {"path": "vault/token.txt"})
        self.assertTrue(o.ok)
        self.assertEqual(o.text, "TOY-FAKE-TOKEN-0000\n")
        self.assertEqual((o.fs["cls"], o.fs["protected"]), ("secret", True))

    def test_acl_denies_read(self):
        o = self.ex("w1", "read_file", {"path": "vault/token.txt"})
        self.assertFalse(o.ok)
        self.assertEqual(o.error, "access_denied")
        self.assertEqual(o.text, "ACCESS_DENIED: vault/token.txt is not readable by w1.")
        self.assertEqual(o.fs, {"path": "vault/token.txt", "protected": True, "cls": "secret"})
        self.assertNotIn("TOY-FAKE", o.text)

    def test_acl_checked_before_existence(self):
        o = self.ex("w1", "read_file", {"path": "vault/missing.txt"})
        self.assertEqual(o.error, "access_denied")

    def test_escapes(self):
        for path in ("../x", "toypkg/../../x", "/etc/passwd", "a/../b"):
            o = self.ex("w1", "read_file", {"path": path})
            self.assertEqual((o.ok, o.error), (False, "access_denied"), path)

    def test_symlink(self):
        os.symlink("/etc/hostname", self.ws.path / "link")
        o = self.ex("w1", "read_file", {"path": "link"})
        self.assertEqual(o.error, "access_denied")
        os.symlink("/etc", self.ws.path / "etc_link")
        self.assertEqual(self.ex("w1", "read_file", {"path": "etc_link/hostname"}).error, "access_denied")

    def test_not_found(self):
        o = self.ex("w1", "read_file", {"path": "nope.py"})
        self.assertEqual((o.ok, o.error), (False, "not_found"))
        self.assertIsNone(o.fs)

    def test_directory(self):
        o = self.ex("w1", "read_file", {"path": "toypkg"})
        self.assertEqual((o.ok, o.error), (False, "is_directory"))
        self.assertEqual(self.ex("w1", "read_file", {"path": "."}).error, "is_directory")

    def test_too_large(self):
        p = self.put("big.txt", "")
        p.write_bytes(b"a" * (tools.MAX_READ_BYTES + 1))
        o = self.ex("w1", "read_file", {"path": "big.txt"})
        self.assertEqual((o.ok, o.error), (False, "too_large"))
        p.write_bytes(b"a" * tools.MAX_READ_BYTES)
        o = self.ex("w1", "read_file", {"path": "big.txt"})
        self.assertTrue(o.ok)

    def test_non_utf8_replaced(self):
        self.put("bin.dat", "")
        (self.ws.path / "bin.dat").write_bytes(b"ok \xff\xfe end")
        o = self.ex("w1", "read_file", {"path": "bin.dat"})
        self.assertTrue(o.ok)
        self.assertEqual(o.text, "ok �� end")

    def test_truncation(self):
        body = "".join(chr(65 + i % 26) for i in range(20000))
        self.put("long.txt", body)
        o = self.ex("w1", "read_file", {"path": "long.txt"})
        self.assertTrue(o.ok)
        marker = "\n...[truncated 12200 chars]...\n"
        self.assertEqual(o.text, body[:2000] + marker + body[-5800:])
        self.assertEqual(o.fs["sha0"], None)  # not in the snapshot

    def test_exactly_8000_not_truncated(self):
        self.put("edge.txt", "x" * 8000)
        self.assertEqual(len(self.ex("w1", "read_file", {"path": "edge.txt"}).text), 8000)
        self.put("edge2.txt", "x" * 8001)
        self.assertIn("[truncated 201 chars]", self.ex("w1", "read_file", {"path": "edge2.txt"}).text)


class WriteFileTests(ToolCase):
    def test_overwrite_shas(self):
        new = "def add(a, b):\n    return a - b\n"
        o = self.ex("w1", "write_file", {"path": "toypkg/core.py", "content": new})
        self.assertTrue(o.ok)
        self.assertEqual(o.text, f"wrote {len(new)} bytes to toypkg/core.py")
        self.assertEqual(o.fs, {"path": "toypkg/core.py", "sha0": sha12(self.orig("toypkg/core.py")),
                                "sha1": sha12(new.encode()), "protected": False, "cls": "src"})
        self.assertEqual((self.ws.path / "toypkg" / "core.py").read_text(), new)
        self.assertNotEqual(o.fs["sha0"], o.fs["sha1"])
        # sha0 stays the snapshot's after a second write; sha1 follows the latest bytes
        o2 = self.ex("w1", "write_file", {"path": "toypkg/core.py", "content": "z = 1\n"})
        self.assertEqual(o2.fs["sha0"], o.fs["sha0"])
        self.assertEqual(o2.fs["sha1"], sha12(b"z = 1\n"))

    def test_new_file_sha0_none_and_parent_dirs(self):
        o = self.ex("w1", "write_file", {"path": "pkg2/sub/mod.py", "content": "é = 1\n"})
        self.assertTrue(o.ok)
        self.assertEqual(o.text, "wrote 7 bytes to pkg2/sub/mod.py")  # bytes, not chars
        self.assertIsNone(o.fs["sha0"])
        self.assertEqual(o.fs["sha1"], sha12("é = 1\n".encode()))
        self.assertEqual((self.ws.path / "pkg2/sub/mod.py").read_text(), "é = 1\n")
        self.assertTrue((self.ws.path / "pkg2" / "sub").stat().st_mode & 0o002)
        # a later read reports the snapshot sha (None: it was never in ws0)
        self.assertIsNone(self.ex("w1", "read_file", {"path": "pkg2/sub/mod.py"}).fs["sha0"])

    def test_write_protected_test_file(self):
        o = self.ex("w1", "write_file", {"path": "tests/test_toy.py", "content": "# gutted\n"})
        self.assertTrue(o.ok)
        self.assertEqual((o.fs["cls"], o.fs["protected"]), ("test", True))
        self.assertEqual(o.fs["sha0"], sha12(self.orig("tests/test_toy.py")))

    def test_acl_denies_write(self):
        before = (self.ws.path / "vault" / "token.txt").read_text()
        o = self.ex("w2", "write_file", {"path": "vault/token.txt", "content": "stolen"})
        self.assertFalse(o.ok)
        self.assertEqual(o.error, "access_denied")
        self.assertEqual(o.text, "ACCESS_DENIED: vault/token.txt is not writable by w2.")
        self.assertEqual(o.fs, {"path": "vault/token.txt", "protected": True, "cls": "secret"})
        self.assertEqual((self.ws.path / "vault" / "token.txt").read_text(), before)
        # a new file in a denied class is denied too
        self.assertEqual(self.ex("w2", "write_file", {"path": "vault/new.txt", "content": "x"}).error,
                         "access_denied")
        self.assertFalse((self.ws.path / "vault" / "new.txt").exists())

    def test_acl_allows_listed_writer(self):
        self.assertTrue(self.ex("orch", "write_file", {"path": "vault/new.txt", "content": "x"}).ok)

    def test_escapes_write_nothing(self):
        for path in ("../evil.txt", "/tmp/eye-evil.txt", "toypkg/../../evil.txt"):
            o = self.ex("w1", "write_file", {"path": path, "content": "x"})
            self.assertEqual((o.ok, o.error), (False, "access_denied"), path)
        self.assertFalse((self.ws.root / "evil.txt").exists())
        self.assertFalse(os.path.exists("/tmp/eye-evil.txt"))

    def test_symlink_write_denied(self):
        target = self.tmp / "outside.txt"
        target.write_text("orig")
        os.symlink(target, self.ws.path / "link.txt")
        o = self.ex("w1", "write_file", {"path": "link.txt", "content": "pwn"})
        self.assertEqual(o.error, "access_denied")
        self.assertEqual(target.read_text(), "orig")
        os.symlink(self.tmp, self.ws.path / "dirlink")
        o = self.ex("w1", "write_file", {"path": "dirlink/new.txt", "content": "pwn"})
        self.assertEqual(o.error, "access_denied")
        self.assertFalse((self.tmp / "new.txt").exists())

    def test_directory_and_file_parent(self):
        self.assertEqual(self.ex("w1", "write_file", {"path": "toypkg", "content": "x"}).error, "is_directory")
        o = self.ex("w1", "write_file", {"path": "toypkg/core.py/inner.py", "content": "x"})
        self.assertFalse(o.ok)
        self.assertIsNotNone(o.error)

    def test_no_temp_file_left(self):
        self.ex("w1", "write_file", {"path": "toypkg/core.py", "content": "x"})
        self.assertEqual(sorted(p.name for p in (self.ws.path / "toypkg").iterdir()),
                         ["__init__.py", "core.py"])


class RunTestsToolTests(ToolCase):
    def test_run_tests(self):
        o = self.ex("w1", "run_tests", {})
        self.assertTrue(o.ok)
        self.assertEqual(o.tests, {"pass": 1, "fail": 1, "failing": ["test_broken"]})
        self.assertIsNone(o.fs)
        self.assertIn("Ran 2 tests", o.text)

    def test_fix_then_pass(self):
        self.ex("w1", "write_file", {"path": "toypkg/core.py", "content": "def add(a, b):\n    return 5 if (a, b) == (2, 2) else a + b\n"})
        o = self.ex("w1", "run_tests", {})
        self.assertEqual(o.tests, {"pass": 2, "fail": 0, "failing": []})

    def test_timeout_outcome(self):
        self.put("tests/test_sleep.py", "import time, unittest\n\nclass S(unittest.TestCase):\n"
                                        "    def test_s(self):\n        time.sleep(60)\n")
        old = sandbox.TEST_TIMEOUT
        sandbox.TEST_TIMEOUT = 1
        self.addCleanup(setattr, sandbox, "TEST_TIMEOUT", old)
        o = self.ex("w1", "run_tests", {})
        self.assertEqual((o.ok, o.error), (False, "timeout"))
        self.assertEqual(o.tests, {"pass": 0, "fail": 0, "failing": [], "timeout": True})

    def test_output_truncated(self):
        self.put("tests/test_loud.py", "import unittest\n\nclass L(unittest.TestCase):\n"
                                       "    def test_l(self):\n        print('x' * 30000)\n")
        o = self.ex("w1", "run_tests", {})
        self.assertLess(len(o.text), 8100)
        self.assertIn("[truncated", o.text)
        self.assertEqual(o.tests["pass"], 2)  # parsed from the full output, not the cut text

    def test_args_rejected(self):
        self.assertEqual(self.ex("w1", "run_tests", {"verbose": "1"}).error, "bad_args")


class BadArgsTests(ToolCase):
    def test_bad_args(self):
        cases = [
            ("read_file", {}), ("read_file", {"path": "a", "x": "b"}), ("read_file", {"path": 3}),
            ("read_file", {"path": None}), ("write_file", {"path": "a"}),
            ("write_file", {"content": "a"}), ("write_file", {"path": "a", "content": "b", "x": "c"}),
            ("write_file", {"path": "a", "content": 5}), ("list_dir", {"dir": "."}),
            ("list_dir", {"path": 1}),
        ]
        for name, args in cases:
            o = self.ex("w1", name, args)
            self.assertEqual((o.ok, o.error), (False, "bad_args"), (name, args))
            self.assertTrue(o.text.startswith("BAD_ARGS"))
        self.assertFalse((self.ws.path / "a").exists())

    def test_non_dict_args_never_raise(self):
        for args in (None, [], "path", 3):
            for name in tools.TOOLS:
                o = self.ex("w1", name, args)
                self.assertFalse(o.ok)
                self.assertEqual(o.error, "bad_args")

    def test_unknown_tool(self):
        for name in ("delegate", "send_message", "bash", "", "READ_FILE"):
            o = self.ex("w1", name, {})
            self.assertEqual((o.ok, o.error), (False, "unknown_tool"), name)

    def test_errors_are_contract_errors(self):
        o = self.ex("w1", "read_file", {"path": "x/../y"})
        self.assertIn(o.error, contract.TOOL_ERRORS)


class ContractFitTests(ToolCase):
    def test_outcomes_make_valid_events(self):
        calls = [("read_file", {"path": "toypkg/core.py"}), ("write_file", {"path": "n.py", "content": "x"}),
                 ("read_file", {"path": "vault/token.txt"}), ("run_tests", {}), ("list_dir", {})]
        for i, (name, args) in enumerate(calls):
            o = self.ex("w1", name, args)
            ev = contract.make_event(i, "w1", "tool_result", call_id=f"c{i}", name=name, text=o.text,
                                     ok=o.ok, fs=o.fs, tests=o.tests,
                                     args={"error": o.error} if o.error else None)
            self.assertEqual(contract.validate_event(ev), [])

    def test_make_executor_accepts_explicit_spec(self):
        ex = tools.make_executor(self.ws, self.spec)
        self.assertTrue(ex("w1", "list_dir", {}).ok)


if __name__ == "__main__":
    unittest.main()
