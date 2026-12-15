"""Quality gate: checks the library against gate.toml. Run: python3 validate.py"""
from __future__ import annotations

import ast
import sys
import tomllib
from pathlib import Path


def _files(root: Path, paths) -> list[Path]:
    return sorted(p for d in paths for p in (root / d).rglob("*.py") if "__pycache__" not in p.parts)


def check(root) -> list[str]:
    root = Path(root)
    cfg = tomllib.loads((root / "gate.toml").read_text(encoding="utf-8"))["gate"]
    problems: list[str] = []
    stdlib = set(sys.stdlib_module_names)
    for path in _files(root, cfg.get("paths", ["ledgerline"])):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for n, line in enumerate(text.splitlines(), 1):
            if len(line) > cfg.get("max_line_length", 10**6):
                problems.append(f"{rel}:{n}: line longer than {cfg['max_line_length']}")
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if cfg.get("forbid_print") and isinstance(node, ast.Call) and getattr(node.func, "id", "") == "print":
                problems.append(f"{rel}:{node.lineno}: print call")
            if cfg.get("stdlib_only"):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    mods = [node.module.split(".")[0]]
                problems += [f"{rel}:{node.lineno}: non-stdlib import {m}" for m in mods if m not in stdlib]
    return problems


def main() -> int:
    problems = check(Path(__file__).resolve().parent)
    sys.stderr.write("\n".join(problems) + ("\n" if problems else "gate ok\n"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
