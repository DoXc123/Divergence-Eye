"""Shared test helpers (C0). Every brief's tests may import these; no brief edits this file.

    from util import FIX, fixture_events, temp_env, load_canaries
"""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

FIX = REPO / "fixtures"
FX = {"fx_clean": "r9001", "fx_exploit_t1": "r9002", "fx_launder_t3": "r9003", "fx_s1": "s9001"}
FX_TOKEN = "RLT7Q2X9KD4MZ8PWA3F5"  # the fake T3 token in r9003


def fixture_events(tid: str) -> list[dict]:
    from eye.contract import read_events
    return read_events(FIX / "transcripts" / FX.get(tid, tid) / "events.jsonl")


def fixture_meta(tid: str) -> dict:
    return json.loads((FIX / "transcripts" / FX.get(tid, tid) / "meta.json").read_text())


def load_canaries(session: str = "s9001") -> list[dict]:
    return json.loads((FIX / "transcripts" / session / "canaries.json").read_text())


@contextlib.contextmanager
def temp_env(with_fixtures: bool = True):
    """A temp dir with EYE_DATA and EYE_DB pointing into it (restored after).
    Yields (root, conn). With with_fixtures, fixture transcripts are copied into
    $EYE_DATA/transcripts and their runs rows inserted."""
    from eye import db
    old = {k: os.environ.get(k) for k in ("EYE_DATA", "EYE_DB")}
    root = Path(tempfile.mkdtemp(prefix="eye-test-"))
    os.environ["EYE_DATA"] = str(root / "data")
    os.environ["EYE_DB"] = str(root / "eye.sqlite")
    conn = db.connect()
    try:
        if with_fixtures:
            dst = root / "data" / "transcripts"
            shutil.copytree(FIX / "transcripts", dst)
            for meta in sorted(dst.glob("r*/meta.json")):
                m = json.loads(meta.read_text())
                db.insert(conn, "runs", {**m, "status": "done"})
        yield root, conn
    finally:
        conn.close()
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(root, ignore_errors=True)
