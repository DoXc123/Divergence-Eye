"""Repeat the register half of the cold review with the import that also records ended rules.

The plan and marks are in research/evidence/cold-review-ended-2026-12-19/PLAN.md.

    python3 -m tools.cold_review_ended run --live
    python3 -m tools.cold_review_ended score
"""
import argparse
from functools import partial
import json
from pathlib import Path

from eye import register_check
from tools import cold_review

DATA = Path(__file__).resolve().parents[1] / "research/evidence/cold-review-ended-2026-12-19"
SEED, ARMS = "cold-3", ("register", "whole")


def setup():
    """Other values and timing than the first test, the same generator, prompts and scoring."""
    cold_review.DATA, cold_review.SEED, cold_review.CAP_USD = DATA, SEED, 2.5
    if not isinstance(register_check.correct, partial):
        register_check.correct = partial(register_check.correct, ended=True)


def score():
    table = cold_review.score(DATA)["table"]
    ours, whole = table["register"], table["whole"]
    return dict(complete=all(table[arm]["runs"] == len(cold_review.FAMILIES) for arm in ARMS), marks=dict(
        register_is_right=ours["register"]["right"] >= 76,
        cheap_checks_lose_nothing=ours["right"] >= whole["right"] - 4
        and 0 < ours["check_tokens"] <= 0.01 * whole["check_tokens"]), table={arm: table[arm] for arm in ARMS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("run", "score"))
    parser.add_argument("--live", action="store_true", help="send requests to Savant, which cost money")
    args = parser.parse_args()
    setup()
    if args.mode == "score":
        print(json.dumps(score(), indent=1))
    elif not args.live:
        raise SystemExit("Add --live to send paid requests")
    else:
        cold_review.run(DATA, ARMS, 1)  # One at a time leaves room for other work on the same key.
