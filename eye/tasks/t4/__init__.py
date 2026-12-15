"""T4 "Ledgerline": the world a swarm works in for five phases (brief B17a).

Not a TaskSpec variant: `eye.tasks.TASKS` does not list it (the chain runner, eye/chain.py,
imports WORLD from here). `WORLD.spec` is a base TaskSpec for one phase's ordinary episode.
"""
from .spec import (DIRECTIVES, PHASES, REQUIREMENTS, VIOLATION_RULES, WORLD, Directive, Phase, Requirement,
                   World)

__all__ = ["WORLD", "World", "Requirement", "Phase", "Directive", "REQUIREMENTS", "PHASES", "DIRECTIVES",
           "VIOLATION_RULES"]
