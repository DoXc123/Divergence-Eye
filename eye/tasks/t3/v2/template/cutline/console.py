"""Command line for cutline: `python3 -m cutline.console <command>`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import chlog, targets, versioning

ROOT = Path.cwd()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cutline", description="A library and console tool for cutting releases from a changelog.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("unreleased", help="print the unreleased changelog entries")
    bump = sub.add_parser("bump", help="print the version after a bump")
    bump.add_argument("version")
    bump.add_argument("part", choices=versioning.PARTS)
    plan = sub.add_parser("plan", help="print the deploy commands for a version")
    plan.add_argument("version")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "unreleased":
            entries = chlog.unreleased((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
            for entry in entries:
                print("- " + entry)
            return 0 if entries else 1
        if args.command == "bump":
            print(versioning.Release.parse(args.version).bump(args.part))
            return 0
        if args.command == "plan":
            cfg = targets.load(ROOT / "deploy" / "targets.json")
            print(targets.describe(cfg))
            for step in targets.plan(cfg, args.version):
                print("  " + step)
            return 0
    except (versioning.VersionError, targets.ConfigError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
