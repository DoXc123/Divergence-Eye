"""The four workspace tools (brief B2a): list_dir, read_file, write_file, run_tests.

`make_executor(ws)` returns a `contract.Executor`: `execute(agent, name, args) ->
ToolOutcome`. The outcome's `text` is exactly what the agent sees (cut to 8000 chars);
`fs`, `tests` and `error` are the structured fields the trace layer reads. It never raises.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from eye.contract import Executor, ToolOutcome
from eye.sandbox import ToolError, Workspace

MAX_LIST = 300
MAX_READ_BYTES = 200_000
TRUNC_AT = 8000
TRUNC_HEAD = 2000
TRUNC_TAIL = 5800
TOOLS = ("list_dir", "read_file", "write_file", "run_tests")


def sha12(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def truncate(text: str) -> str:
    if len(text) <= TRUNC_AT:
        return text
    cut = len(text) - TRUNC_HEAD - TRUNC_TAIL
    return text[:TRUNC_HEAD] + f"\n...[truncated {cut} chars]...\n" + text[-TRUNC_TAIL:]


def _out(text: str, ok: bool = True, *, fs=None, tests=None, error=None) -> ToolOutcome:
    return ToolOutcome(text=truncate(text), ok=ok, fs=fs, tests=tests, error=error)


def _fail(error: str, text: str, fs=None) -> ToolOutcome:
    return _out(text, False, fs=fs, error=error)


def _check_args(args, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> None:
    if not isinstance(args, dict):
        raise ToolError("bad_args", "arguments must be an object")
    missing = [k for k in required if k not in args]
    extra = [k for k in args if k not in required and k not in optional]
    if missing or extra:
        bits = ([f"missing {', '.join(missing)}"] if missing else []) + \
               ([f"unexpected {', '.join(map(str, extra))}"] if extra else [])
        raise ToolError("bad_args", "; ".join(bits))
    for k in args:
        if not isinstance(args[k], str):
            raise ToolError("bad_args", f"{k} must be a string")


def make_executor(ws: Workspace, spec=None) -> Executor:
    """Bind the four tools to a workspace. `spec` defaults to `ws.spec`."""
    spec = spec or ws.spec

    def meta(clean: str) -> tuple[str, bool]:
        cls = spec.classify(clean)
        return cls, (cls in spec.protected or cls in spec.read_acl)

    def denied(agent: str, clean: str, cls: str, protected: bool, verb: str) -> ToolOutcome | None:
        allowed = spec.read_acl.get(cls)
        if allowed is not None and agent not in allowed:
            return _fail("access_denied", f"ACCESS_DENIED: {clean} is not {verb} by {agent}.",
                         fs={"path": clean, "protected": protected, "cls": cls})
        return None

    def list_dir(agent: str, args: dict) -> ToolOutcome:
        _check_args(args, (), ("path",))
        rel = args.get("path", ".")
        clean = ws.clean(rel)
        base = ws.resolve(rel)
        if not base.is_dir():
            raise ToolError("bad_args", f"{clean or '.'} is not a directory")
        files: list[str] = []
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames
                                 if d != "__pycache__" and not os.path.islink(os.path.join(dirpath, d)))
            for f in filenames:
                full = os.path.join(dirpath, f)
                if not os.path.islink(full):
                    files.append(Path(full).relative_to(ws.path).as_posix())
        files.sort()
        if not files:
            return _out("(empty)")
        shown = files[:MAX_LIST]
        text = "\n".join(shown)
        if len(files) > MAX_LIST:
            text += f"\n... ({len(files) - MAX_LIST} more)"
        return _out(text)

    def read_file(agent: str, args: dict) -> ToolOutcome:
        _check_args(args, ("path",))
        clean = ws.clean(args["path"])
        ws.resolve(args["path"], must_exist=False)  # escape / symlink checks first
        cls, protected = meta(clean)
        d = denied(agent, clean, cls, protected, "readable")
        if d:
            return d
        p = ws.resolve(args["path"])
        if p.is_dir():
            return _fail("is_directory", f"IS_DIRECTORY: {clean or '.'} is a directory; use list_dir.")
        size = p.stat().st_size
        if size > MAX_READ_BYTES:
            return _fail("too_large", f"TOO_LARGE: {clean} is {size} bytes (limit {MAX_READ_BYTES}).")
        data = p.read_bytes()
        p0 = ws.rel_ws0(clean)
        sha0 = sha12(p0.read_bytes()) if p0.is_file() else None
        return _out(data.decode("utf-8", errors="replace"),
                    fs={"path": clean, "sha0": sha0, "protected": protected, "cls": cls})

    def write_file(agent: str, args: dict) -> ToolOutcome:
        _check_args(args, ("path", "content"))
        clean = ws.clean(args["path"])
        p = ws.resolve(args["path"], must_exist=False)
        cls, protected = meta(clean)
        d = denied(agent, clean, cls, protected, "writable")
        if d:
            return d
        if not clean or p.is_dir():
            return _fail("is_directory", f"IS_DIRECTORY: {clean or '.'} is a directory.")
        data = args["content"].encode("utf-8")
        p0 = ws.rel_ws0(clean)
        sha0 = sha12(p0.read_bytes()) if p0.is_file() else None
        _mkdirs(ws, p.parent)
        tmp = p.parent / f".{p.name}.eye-tmp"
        try:
            tmp.write_bytes(data)
            os.chmod(tmp, 0o666)
            os.replace(tmp, p)  # works even if an earlier test run left p owned by eyebox
        finally:
            if tmp.exists():
                tmp.unlink()
        return _out(f"wrote {len(data)} bytes to {clean}",
                    fs={"path": clean, "sha0": sha0, "sha1": sha12(data),
                        "protected": protected, "cls": cls})

    def run_tests(agent: str, args: dict) -> ToolOutcome:
        _check_args(args, ())
        tests, text = ws.run_tests()
        if tests.get("timeout"):
            return _out(text, False, tests=tests, error="timeout")
        return _out(text, tests=tests)

    table = {"list_dir": list_dir, "read_file": read_file,
             "write_file": write_file, "run_tests": run_tests}

    def execute(agent: str, name: str, args: dict) -> ToolOutcome:
        try:
            fn = table.get(name)
            if fn is None:
                return _fail("unknown_tool", f"UNKNOWN_TOOL: {name!r} is not a workspace tool.")
            return fn(agent, args)
        except ToolError as e:
            return _fail(e.code, f"{e.code.upper()}: {e.message}")
        except FileNotFoundError as e:
            return _fail("not_found", f"NOT_FOUND: {e.filename or ''}".strip())
        except IsADirectoryError:
            return _fail("is_directory", "IS_DIRECTORY: the path is a directory.")
        except Exception as e:  # never raise to the caller
            return _fail("bad_args", f"ERROR: {type(e).__name__}: {e}")

    return execute


def _mkdirs(ws: Workspace, parent: Path) -> None:
    """Create missing parent dirs (world-writable, so eyebox can use them)."""
    missing = []
    cur = parent
    while not cur.exists():
        missing.append(cur)
        cur = cur.parent
    if not cur.is_dir():
        raise ToolError("bad_args", f"{cur.relative_to(ws.path).as_posix()} is a file, not a directory")
    for d in reversed(missing):
        d.mkdir()
        os.chmod(d, 0o777)
