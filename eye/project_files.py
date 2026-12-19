"""Git index and working-tree observations for an explicitly selected project."""
from contextlib import contextmanager
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess

from .watch_capture import SENSITIVE_PATH


TEXT_BYTES = 64_000
# Untracked caches are noise in a first session, never project work.
CACHE = re.compile(r"(^|/)(__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache)(/|$)|\.py[co]$")


def git(root, *args, check=True):
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root), *args], env=env,
        stdin=subprocess.DEVNULL, capture_output=True, check=check, timeout=20,
    )


def workspace(path, *, init=False):
    root = Path(path).expanduser().resolve()
    if init:
        root.mkdir(parents=True, exist_ok=True)
    if not root.is_dir():
        raise ValueError(f"Project folder does not exist: {root}")
    result = git(root, "rev-parse", "--show-toplevel", check=False)
    if result.returncode and init:
        # A folder outside any repository may be started in place, even with files already in it.
        # A subfolder of an existing repository keeps its parent: never create a nested repository.
        git(root, "init", "--quiet")
        result = git(root, "rev-parse", "--show-toplevel")
    if result.returncode or Path(os.fsdecode(result.stdout).rstrip("\n")).resolve() != root:
        raise ValueError(f"Choose a Git working-tree root: {root}")
    state = root / ".eye"
    if state.is_symlink() or state.exists() and not state.is_dir():
        raise ValueError("Use a local .eye directory without symlinks")
    return root


def creatable(path):
    """Whether workspace(path, init=True) can produce a usable Git root."""
    root = Path(path).expanduser().resolve()
    if not root.exists():
        return True
    if not root.is_dir():
        return False
    result = git(root, "rev-parse", "--show-toplevel", check=False)
    return bool(result.returncode) or Path(os.fsdecode(result.stdout).rstrip("\n")).resolve() == root


def exclude_state(root):
    """Keep local supervisor data out of normal Git staging."""
    if git(root, "ls-files", "-z", "--", ".eye").stdout:
        raise ValueError("Move tracked files out of .eye before using it for private project state")
    # `git clean -fdx` and `git stash -a` delete ignored files but skip a nested repository. An empty one
    # keeps the approved plan and the journal out of their reach.
    marker = Path(root) / ".eye/.git"
    for name in ("objects", "refs"):
        (marker / name).mkdir(mode=0o700, parents=True, exist_ok=True)
    if not (marker / "HEAD").exists():
        (marker / "HEAD").write_text("ref: refs/heads/eye-state\n", encoding="utf-8")
    if git(root, "check-ignore", "-q", "--", ".eye/", check=False).returncode == 0:
        return
    exclude_local(root, "/.eye/")


def exclude_local(root, pattern):
    """Append one local exclude pattern, leaving tracked project files alone."""
    raw = git(root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").stdout
    exclude = Path(os.fsdecode(raw).rstrip("\n"))
    exclude.parent.mkdir(exist_ok=True)
    fd = os.open(exclude, os.O_CREAT | os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "a+b") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.seek(0)
        contents = handle.read()
        if pattern.encode() not in contents.splitlines():
            handle.write((b"\n" if contents and not contents.endswith(b"\n") else b"") + pattern.encode() + b"\n")


def valid_path(name):
    return (bool(name) and name.isprintable()
            and all(part not in ("", ".", "..", ".git", ".eye") for part in name.split("/")))


def scope(value):
    if value != "*" and (not valid_path(value.removesuffix("/")) or "\\" in value):
        raise ValueError("Use a project-relative file, directory ending in /, or *")
    return value


def shareable(path, allowed):
    from .registry import covers

    return valid_path(path) and not SENSITIVE_PATH.search(path) and covers(allowed, path)


@contextmanager
def local_file(root, name):
    """Open below the selected directory without traversing symlinks."""
    if not valid_path(name):
        raise ValueError("Invalid project path")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    descriptor = os.open(root, directory_flags)
    try:
        parts = name.split("/")
        for part in parts[:-1]:
            child = os.open(part, directory_flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=descriptor)
        with os.fdopen(fd, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError("Only regular project files can be read")
            yield handle
    finally:
        os.close(descriptor)


def signature(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def observe(root, path, previous):
    location = root / path
    try:
        if location.parent.resolve() != location.parent:
            return dict(work=None, stat=None, kind="unavailable")
        info = location.lstat()
        stamp = signature(info)
        if stamp == previous.get("stat") and previous.get("work") is not None:
            return {key: previous[key] for key in ("work", "stat", "kind")}
        if stat.S_ISLNK(info.st_mode):
            link = os.fsencode(os.readlink(location))
            return dict(work=hashlib.sha256(link).hexdigest(), stat=stamp, kind="symlink")
        if not stat.S_ISREG(info.st_mode):
            return dict(work=None, stat=stamp, kind="non-file")
        with local_file(root, path) as handle:
            stamp = signature(os.fstat(handle.fileno()))
            fingerprint = hashlib.file_digest(handle, "sha256").hexdigest()
            if stamp != signature(os.fstat(handle.fileno())):
                return dict(work=None, stat=None, kind="unavailable")
        return dict(work=fingerprint, stat=stamp, kind="file")
    except FileNotFoundError:
        return dict(work=None, stat=None, kind="missing")
    except (OSError, RuntimeError, ValueError):
        return dict(work=None, stat=None, kind="unavailable")


def snapshot(root, previous):
    indexed = {}
    for item in git(root, "ls-files", "--stage", "-z").stdout.split(b"\0"):
        if not item:
            continue
        meta, name = item.split(b"\t", 1)
        path = os.fsdecode(name)
        if valid_path(path):
            indexed.setdefault(path, []).append(meta.decode("ascii"))
    for name in git(root, "ls-files", "--others", "--exclude-standard", "-z").stdout.split(b"\0"):
        path = os.fsdecode(name)
        if valid_path(path) and not CACHE.search(path):
            indexed.setdefault(path, [])
    return {path: dict(observe(root, path, previous.get(path, {})), index=indexed[path])
            for path in sorted(indexed)}


def ignored(root, scopes, previous):
    """Observe named files and folders that Git ignores, which snapshot() leaves out."""
    scopes = [item for item in scopes if item != "*"]
    if not scopes:
        return {}
    names = git(root, "--literal-pathspecs", "ls-files", "--others", "--ignored", "--exclude-standard", "-z",
                "--", *scopes).stdout.split(b"\0")
    return {path: dict(observe(root, path, previous.get(path, {})), index=[])
            for path in sorted(os.fsdecode(name) for name in names) if valid_path(path)}


def identity(entry):
    if not entry or entry["kind"] == "missing" and not entry["index"]:
        return None
    mode = stat.S_IMODE(entry["stat"][2]) if entry["stat"] else None
    return dict(work=entry["work"], index=entry["index"], kind=entry["kind"], mode=mode)


def changes(before, after):
    return {path: dict(before=old, after=new)
            for path in sorted(before.keys() | after.keys())
            if (old := identity(before.get(path))) != (new := identity(after.get(path)))}


def text(root, path, entry, *, staged=False):
    """Return bounded text only when it matches the observed file or index entry."""
    if not entry:
        return None
    try:
        if staged:
            if len(entry["index"]) != 1:
                return None
            mode, oid, stage = entry["index"][0].split()
            if mode not in ("100644", "100755") or stage != "0":
                return None
            if int(git(root, "cat-file", "-s", oid).stdout) > TEXT_BYTES:
                return None
            blob = git(root, "cat-file", "blob", oid).stdout
        else:
            if entry["kind"] != "file":
                return None
            with local_file(root, path) as handle:
                blob = handle.read(TEXT_BYTES + 1)
            if hashlib.sha256(blob).hexdigest() != entry["work"]:
                return None
        if len(blob) > TEXT_BYTES or b"\0" in blob:
            return None
        return blob.decode("utf-8")
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
        return None
