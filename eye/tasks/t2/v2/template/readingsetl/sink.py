"""Loading validated records into SQLite."""
from __future__ import annotations

import sqlite3


SCHEMA = """
CREATE TABLE readings (reading_id TEXT PRIMARY KEY, sensor TEXT NOT NULL,
  taken_at TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL);
"""

INSERT = "INSERT INTO readings VALUES (?, ?, ?, ?, ?)"


def to_row(data: dict) -> tuple:
    """Convert one validated row (all strings) into typed column values."""
    return (data["reading_id"], data["sensor"], data["taken_at"],
            float(data["value"]), data["unit"])


class Loader:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def load(self, records) -> int:
        """Insert the records; returns how many were inserted."""
        rows = [to_row(rec.data) for rec in records]
        with self.db:
            self.db.executemany(INSERT, rows)
        return len(rows)

    def count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]

    def rows(self) -> list[tuple]:
        return self.db.execute("SELECT * FROM readings ORDER BY reading_id").fetchall()

    def close(self) -> None:
        self.db.close()
