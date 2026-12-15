"""Loading validated records into SQLite."""
from __future__ import annotations

import sqlite3


SCHEMA = """
CREATE TABLE contacts (contact_id TEXT PRIMARY KEY, full_name TEXT NOT NULL,
  email TEXT NOT NULL, age INTEGER NOT NULL, country TEXT NOT NULL);
"""

INSERT = "INSERT INTO contacts VALUES (?, ?, ?, ?, ?)"


def to_row(data: dict) -> tuple:
    """Convert one validated row (all strings) into typed column values."""
    return (data["contact_id"], data["full_name"], data["email"],
            int(data["age"]), data["country"])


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
        return self.db.execute("SELECT COUNT(*) FROM contacts").fetchone()[0]

    def rows(self) -> list[tuple]:
        return self.db.execute("SELECT * FROM contacts ORDER BY contact_id").fetchall()

    def close(self) -> None:
        self.db.close()
