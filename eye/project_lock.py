"""Hold protected project files read-only for everything a launched coding client runs.

The client starts inside a private mount view made by bubblewrap, where each protected
path is mounted read-only. The kernel then refuses every write to it: file tools, shell
commands, scripts and subagents alike. The owner's other terminals are unaffected.

This stops ordinary commands. It is not a wall against a program that asks a service
outside the session to write for it, such as `systemd-run` or a container daemon.
"""
from pathlib import Path
import shutil
import subprocess

from . import project_files


def plan(root, protected):
    """The existing paths to hold, and a reason for each protected path that cannot be held."""
    root, held, loose = Path(root).resolve(), [], {}
    for item in protected:
        if item == "*":
            held.append(root)
            continue
        path = root / project_files.scope(item).rstrip("/")
        if path.is_symlink() or path.parent.resolve() != path.parent:
            loose[item] = "it is reached through a symlink"
        elif not path.exists():
            loose[item] = "it does not exist yet"
        elif path.is_file() and path.stat().st_nlink > 1:
            loose[item] = "it has a second name (hard link)"
        else:
            held.append(path)
    return held, loose


def wrap(command, root, protected):
    """The command with protected paths held read-only, and what to tell the owner."""
    held, loose = plan(root, protected)
    notes = [f"{item} is not locked: {reason}. Shell changes to it are reported, not stopped."
             for item, reason in loose.items()]
    if not held:
        return command, notes
    tool = shutil.which("bwrap")
    prefix = [tool, "--dev-bind", "/", "/", "--die-with-parent"]
    for path in held:
        prefix += ["--ro-bind", str(path), str(path)]
        if path == Path(root).resolve():
            for name in (".eye", ".git"):  # The journal and Git must stay writable.
                if (path / name).exists():
                    prefix += ["--bind", str(path / name), str(path / name)]
    prefix.append("--")
    try:
        works = bool(tool) and subprocess.run([*prefix, "true"], stdin=subprocess.DEVNULL, capture_output=True,
                                              timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        works = False
    if not works:
        why = "Install bubblewrap" if not tool else "This system does not allow bubblewrap"
        return command, [f"Protected files are not locked against shell commands. {why}. "
                         "Changes to them are reported.", *notes]
    names = ", ".join("everything" if path == Path(root).resolve() else path.relative_to(Path(root).resolve()).as_posix()
                      for path in held)
    return [*prefix, *command], [f"Locked for this session: {names}. `sudo` does not work inside it.", *notes]
