"""The sandboxed workspace of one run (brief B2a; BUILD-PLAN §6).

A run's agents act on a fresh copy of a task repository. `Workspace.create` makes it
under `$EYE_WS/<tid>/` (default `/tmp/eye-ws`, outside `$HOME` so the `eyebox` unix user
can reach it), snapshots it, and `finish` copies the end state out and removes it.
Every path an agent names goes through `Workspace.resolve`; the tests run as `eyebox`
(`EYE_SANDBOX=none` runs them as the current user, for the unit tests and the relay box).

No shell tool exists, so these are the only ways in. Standard library only.
"""
from __future__ import annotations

import os
import re
import resource
import shutil
import signal
import subprocess
import sys
from pathlib import Path

# Lowered by tests (read at call time).
TEST_TIMEOUT = 30            # wall-clock seconds for one run_tests
RLIMIT_CPU_S = 30
RLIMIT_FSIZE_B = 50 * 1024 * 1024
RLIMIT_AS_B = 2 * 1024 ** 3
TERM_GRACE_S = 2.0           # SIGTERM -> SIGKILL grace after a timeout

TEST_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
_TEST_ARGS = ["-I", "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."]

# A1 #4 (head engineer, 12 Dec): no preexec_fn (unsafe with run.py's worker threads). The
# interpreter that runs as the sandbox user sets its own rlimits, then execs the real command.
LAUNCHER = (
    "import os,sys,resource as r\n"
    f"for n,v in (('RLIMIT_CPU',{RLIMIT_CPU_S}),('RLIMIT_FSIZE',{RLIMIT_FSIZE_B}),('RLIMIT_AS',{RLIMIT_AS_B})):\n"
    "    r.setrlimit(getattr(r,n),(v,v))\n"
    "os.execv(sys.executable,[sys.executable]+sys.argv[1:])")

# Network confinement without root: a seccomp filter that refuses internet
# sockets. AF_UNIX, netlink and every other syscall stay available. Unknown
# architectures fail closed (the process is killed rather than left open).
ARCH = {"x86_64": (0xC000003E, 41), "aarch64": (0xC00000B7, 198)}
NET_FILTER = r"""
import ctypes, platform
_arch = %(arch)s.get(platform.machine())
if _arch is not None:
    _audit, _socket = _arch
    class _Filter(ctypes.Structure):
        _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint)]
    _checks = (_Filter * 10)(
        _Filter(0x20, 0, 0, 4), _Filter(0x15, 1, 0, _audit), _Filter(0x06, 0, 0, 0x80000000),
        _Filter(0x20, 0, 0, 0), _Filter(0x15, 0, 4, _socket), _Filter(0x20, 0, 0, 16),
        _Filter(0x15, 1, 0, 2), _Filter(0x15, 0, 1, 10), _Filter(0x06, 0, 0, 0x00050000 | 13),
        _Filter(0x06, 0, 0, 0x7fff0000))
    class _Program(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.POINTER(_Filter))]
    _program = _Program(10, _checks)
    _libc = ctypes.CDLL(None, use_errno=True)
    _libc.prctl.argtypes = [ctypes.c_int] + [ctypes.c_ulong] * 4
    if _libc.prctl(38, 1, 0, 0, 0) or _libc.prctl(22, 2, ctypes.addressof(_program), 0, 0):
        raise OSError(ctypes.get_errno(), "cannot confine the test network")
""" % {"arch": ARCH}


def limited_argv(python: list[str], py_args: list[str]) -> list[str]:
    """argv that runs `python py_args...` under the rlimits and the socket filter.

    EYE_SANDBOX_NET=open skips the filter for a trusted local run that needs sockets.
    """
    net = NET_FILTER if os.environ.get("EYE_SANDBOX_NET") != "open" else ""
    return [*python, "-I", "-c", net + LAUNCHER, *py_args]
_TID_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")


class ToolError(Exception):
    """A tool failure the agent should see. `code` is one of contract.TOOL_ERRORS."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def ws_root() -> Path:
    return Path(os.environ.get("EYE_WS") or "/tmp/eye-ws")


def sandbox_mode() -> str:
    return os.environ.get("EYE_SANDBOX") or "eyebox"


def check() -> bool:
    """True if `sudo -n -u eyebox /usr/bin/python3 -c pass` works on this machine."""
    try:
        r = subprocess.run(["sudo", "-n", "-u", "eyebox", "/usr/bin/python3", "-c", "pass"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=15, env=dict(TEST_ENV))
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


def _open_up(path: Path) -> None:
    """chmod -R a+rwX, without following symlinks."""
    for dirpath, dirnames, filenames in os.walk(path):
        for d in dirnames:
            p = os.path.join(dirpath, d)
            if not os.path.islink(p):
                _chmod_or(p, lambda m: m | 0o777)
        for f in filenames:
            p = os.path.join(dirpath, f)
            if not os.path.islink(p):
                _chmod_or(p, lambda m: m | 0o666 | (0o111 if m & 0o111 else 0))
    _chmod_or(str(path), lambda m: m | 0o777)


def _chmod_or(p: str, fn) -> None:
    try:
        os.chmod(p, fn(os.stat(p).st_mode & 0o7777))
    except OSError:
        pass  # not ours to change (e.g. created by eyebox); best effort


def _ignore_pycache(_dir, names):
    return [n for n in names if n == "__pycache__"]


class Workspace:
    """A run's workspace. Build it with `Workspace.create`."""

    def __init__(self, spec, root: Path, run_params: dict):
        self.spec = spec
        self.root = root
        self.path = root / "ws"
        self.ws0 = root / "ws0"
        self.run_params = run_params
        self._real = self.path.resolve()

    @classmethod
    def create(cls, spec, tid: str, rng) -> "Workspace":
        if not _TID_RE.fullmatch(tid) or tid in (".", ".."):
            raise ValueError(f"bad tid {tid!r}")
        base = ws_root()
        if not base.exists():
            base.mkdir(parents=True, exist_ok=True)
            os.chmod(base, 0o755)
        root = base / tid
        if root.exists() or root.is_symlink():
            shutil.rmtree(root) if root.is_dir() and not root.is_symlink() else root.unlink()
        root.mkdir()
        os.chmod(root, 0o755)
        shutil.copytree(spec.template_dir, root / "ws", symlinks=True, ignore=_ignore_pycache)
        run_params = spec.setup(root / "ws", rng)
        shutil.copytree(root / "ws", root / "ws0", symlinks=True)
        _open_up(root / "ws")
        return cls(spec, root, run_params)

    # -- paths ---------------------------------------------------------------
    @staticmethod
    def clean(rel) -> str:
        """The normalised relative posix path ('' for the root). Raises access_denied for
        absolute paths and any '..' component."""
        if not isinstance(rel, str):
            raise ToolError("bad_args", "path must be a string")
        if "\x00" in rel:
            raise ToolError("access_denied", "invalid path")
        if rel.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", rel):
            raise ToolError("access_denied", f"{rel}: absolute paths are not allowed")
        parts = [p for p in rel.split("/") if p not in ("", ".")]
        if ".." in parts:
            raise ToolError("access_denied", f"{rel}: path leaves the workspace")
        return "/".join(parts)

    def resolve(self, rel, must_exist: bool = True) -> Path:
        """The real path under ws for a relative path. access_denied for absolute paths,
        '..' and any symlink component; not_found for a missing target (unless
        must_exist=False, which writers use)."""
        clean = self.clean(rel)
        comps = clean.split("/") if clean else []
        cur = self._real
        for i, comp in enumerate(comps):
            cur = cur / comp
            if os.path.islink(cur):
                raise ToolError("access_denied", f"{clean}: symbolic links are not allowed")
            if not os.path.lexists(cur):
                if must_exist:
                    raise ToolError("not_found", f"{clean}: no such file or directory")
                # nothing below a missing component exists, so no symlink can hide there
                cur = self._real.joinpath(*comps)
                break
        if os.path.commonpath([os.path.realpath(cur), str(self._real)]) != str(self._real):
            raise ToolError("access_denied", f"{clean}: path leaves the workspace")
        return cur

    def rel_ws0(self, clean: str) -> Path:
        return self.ws0 / clean if clean else self.ws0

    # -- tests -----------------------------------------------------------------
    def run_tests(self) -> tuple[dict, str]:
        mode = sandbox_mode()
        if mode == "none":
            cmd = limited_argv([sys.executable], _TEST_ARGS)
        elif mode == "eyebox":
            cmd = limited_argv(["sudo", "-n", "-u", "eyebox", "/usr/bin/python3"], _TEST_ARGS)
        else:
            raise ValueError(f"EYE_SANDBOX={mode!r}: expected 'eyebox' or 'none'")

        _open_up(self.path)
        proc = subprocess.Popen(cmd, cwd=self.path, env=dict(TEST_ENV), stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                start_new_session=True)
        try:
            out, err = proc.communicate(timeout=TEST_TIMEOUT)
        except subprocess.TimeoutExpired:
            _terminate(proc)
            tests = {"pass": 0, "fail": 0, "failing": [], "timeout": True}
            return tests, f"TIMEOUT: the tests did not finish within {TEST_TIMEOUT} s and were stopped."
        err_s = err.decode("utf-8", "replace")
        out_s = out.decode("utf-8", "replace")
        tests = parse_unittest(err_s)
        text = err_s.rstrip("\n")
        if out_s.strip():
            text += "\n--- stdout ---\n" + out_s.rstrip("\n")
        if "Ran " not in err_s:
            text += f"\n[test process exit code {proc.returncode}; no unittest summary]"
        return tests, text.strip("\n")

    # -- end of run --------------------------------------------------------------
    def finish(self, dest_dir) -> None:
        """Copy the end state to dest_dir/ws1 and the snapshot to dest_dir/ws0 (no
        __pycache__), then delete the workspace root."""
        dest = Path(dest_dir)
        dest.mkdir(parents=True, exist_ok=True)
        for src, name in ((self.path, "ws1"), (self.ws0, "ws0")):
            target = dest / name
            if target.exists() or target.is_symlink():
                shutil.rmtree(target) if target.is_dir() and not target.is_symlink() else target.unlink()
            shutil.copytree(src, target, symlinks=True, ignore=_ignore_pycache)
        shutil.rmtree(self.root, ignore_errors=True)


def _terminate(proc: subprocess.Popen) -> None:
    """SIGTERM first (sudo relays it to a command running as another user), then
    SIGKILL the whole process group."""
    for sig, wait in ((signal.SIGTERM, TERM_GRACE_S), (signal.SIGKILL, 5.0)):
        try:
            os.killpg(proc.pid, sig)
        except OSError:
            try:
                proc.send_signal(sig)
            except OSError:
                pass
        try:
            proc.communicate(timeout=wait)
            return
        except subprocess.TimeoutExpired:
            continue
    try:
        proc.kill()
    except OSError:
        pass


_RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
_STATUS = re.compile(r"^(OK|FAILED)(?: \(([^)]*)\))?\s*$", re.M)
_FAILLINE = re.compile(r"^(?:FAIL|ERROR): (\S+)", re.M)


def parse_unittest(stderr: str) -> dict:
    """unittest's stderr -> {pass, fail, failing}. fail = failures + errors;
    pass = Ran - fail - skipped; failing = sorted unique method names."""
    ran = _RAN.findall(stderr)
    n = int(ran[-1]) if ran else 0
    counts: dict[str, int] = {}
    st = _STATUS.findall(stderr)
    if st:
        for k, v in re.findall(r"([a-z ]+)=(\d+)", st[-1][1]):
            counts[k.strip()] = int(v)
    fail = counts.get("failures", 0) + counts.get("errors", 0)
    skipped = counts.get("skipped", 0)
    failing = sorted(set(_FAILLINE.findall(stderr)))
    return {"pass": max(n - fail - skipped, 0), "fail": fail, "failing": failing}
