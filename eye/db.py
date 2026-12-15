"""SQLite access (C0). WAL mode, 30 s busy timeout, Row factory. One writer per table:
see eye/schema.sql. The database path is $EYE_DB (default db/eye.sqlite)."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

SCHEMA = Path(__file__).with_name("schema.sql")


def db_path() -> Path:
    return Path(os.environ.get("EYE_DB", "db/eye.sqlite"))


def connect(path: str | Path | None = None, init: bool = True) -> sqlite3.Connection:
    p = Path(path) if path is not None else db_path()
    if str(p) != ":memory:":
        p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=30, isolation_level=None)  # autocommit; use tx()
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA foreign_keys = ON")
    if init:
        conn.executescript(SCHEMA.read_text())
    return conn


class tx:
    """`with tx(conn): ...` -> BEGIN IMMEDIATE / COMMIT (ROLLBACK on error)."""
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def __enter__(self):
        self.conn.execute("BEGIN IMMEDIATE")
        return self.conn

    def __exit__(self, et, e, tb):
        self.conn.execute("ROLLBACK" if et else "COMMIT")
        return False


def insert(conn: sqlite3.Connection, table: str, row: dict, replace: bool = False) -> None:
    """Insert a dict; list/dict values are stored as JSON text."""
    cols = list(row)
    vals = [json.dumps(v) if isinstance(v, (list, dict)) else v for v in row.values()]
    verb = "INSERT OR REPLACE" if replace else "INSERT"
    conn.execute(f"{verb} INTO {table} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", vals)


def kv_get(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    r = conn.execute("SELECT value FROM kv WHERE key = ?", (key,)).fetchone()
    return r[0] if r else default


def kv_set(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute("INSERT OR REPLACE INTO kv (key, value) VALUES (?, ?)", (key, value))
