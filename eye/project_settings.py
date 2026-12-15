"""Local cockpit preferences and settings addressed to one live supervisor run."""
import os
from pathlib import Path
import re

from . import mission, project_files


def home():
    return Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local" / "state").expanduser() / "divergence-eye"


def preferences_path(root):
    return home() / "cockpit" / f"{mission.digest(str(root))}.json"


def allowance_path(root):
    return preferences_path(root).with_suffix(".allowance.json")


def session_path(run):
    if not isinstance(run, str) or not re.fullmatch(r"[0-9a-f]{32}", run):
        raise ValueError("Invalid supervisor run")
    return home() / "sessions" / f"{run}.json"


def runtime(data):
    result = {}
    for key in ("remote", "auto_check", "review_history"):
        value = data.get(key, False)
        if type(value) is not bool:
            raise ValueError(f"Invalid {key} setting")
        result[key] = value
    for key in ("share", "protect"):
        values = data.get(key, [])
        if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
            raise ValueError(f"Use one {key} path per line")
        result[key] = list(dict.fromkeys(project_files.scope(value.strip()) for value in values if value.strip()))
    if result["remote"] and not result["share"]:
        raise ValueError("Choose at least one path to share with Savant")
    if result["review_history"] and not result["remote"]:
        raise ValueError("Conversation context requires Savant review")
    return result
