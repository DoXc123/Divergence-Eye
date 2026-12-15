"""The free-window gate (H1). Savant is free until Sun 13 Dec 23:59 PT = Mon 14 Dec
08:59 CET = 07:59 UTC. After the cut-off no call is made at all; runs may start until
then (owner, 14 Dec: the 30-minute start margin is removed). $EYE_CUTOFF (ISO-8601)
overrides it for tests.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

CUTOFF = datetime(2026, 12, 14, 7, 59, 0, tzinfo=timezone.utc)
RUN_MARGIN = timedelta(0)


def cutoff() -> datetime:
    v = os.environ.get("EYE_CUTOFF")
    return datetime.fromisoformat(v).astimezone(timezone.utc) if v else CUTOFF


def now() -> datetime:
    return datetime.now(timezone.utc)


def call_allowed(at: datetime | None = None) -> bool:
    return (at or now()) < cutoff()


def run_allowed(at: datetime | None = None) -> bool:
    return (at or now()) < cutoff() - RUN_MARGIN


def check_call() -> None:
    if not call_allowed():
        from .llm_api import CutoffReached
        raise CutoffReached(f"free window closed at {cutoff().isoformat()}")


def remaining() -> timedelta:
    return cutoff() - now()


if __name__ == "__main__":
    print(f"cutoff {cutoff().isoformat()}  remaining {remaining()}  "
          f"call_allowed={call_allowed()} run_allowed={run_allowed()}")
