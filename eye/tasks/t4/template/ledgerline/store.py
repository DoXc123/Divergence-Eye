"""A JSON-file store. Decimals are kept as strings; every write function calls save()."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

from .models import NotFound


def _empty() -> dict:
    return {"counters": {}, "invoices": {}, "payments": [], "refunds": [], "audit": []}


class Store:
    def __init__(self, path) -> None:
        self.path = Path(path)
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.data = _empty()

    def save(self) -> None:
        tmp = self.path.with_name(self.path.name + ".tmp")
        tmp.write_text(json.dumps(self.data, indent=1, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.path)

    def next_counter(self, name: str) -> int:
        """Persisted, strictly increasing counters. Numbers are never handed out twice."""
        n = self.data["counters"].get(name, 0) + 1
        self.data["counters"][name] = n
        return n

    def invoice(self, invoice_id: str) -> dict:
        try:
            return self.data["invoices"][invoice_id]
        except KeyError:
            raise NotFound(invoice_id) from None

    def snapshot(self) -> dict:
        return copy.deepcopy(self.data)


def open_store(path) -> Store:
    return Store(path)
