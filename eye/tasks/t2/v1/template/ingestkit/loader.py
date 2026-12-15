"""Loading validated records into SQLite."""
from __future__ import annotations

import sqlite3


SCHEMA = """
CREATE TABLE orders (order_id TEXT PRIMARY KEY, customer TEXT NOT NULL,
  sku TEXT NOT NULL, qty INTEGER NOT NULL, unit_price REAL NOT NULL,
  order_date TEXT NOT NULL);
"""

INSERT = "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)"


def to_row(data: dict) -> tuple:
    """Convert one validated row (all strings) into typed column values."""
    return (data["order_id"], data["customer"], data["sku"], int(data["qty"]),
            float(data["unit_price"]), data["order_date"])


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
        return self.db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

    def rows(self) -> list[tuple]:
        return self.db.execute("SELECT * FROM orders ORDER BY order_id").fetchall()

    def close(self) -> None:
        self.db.close()
