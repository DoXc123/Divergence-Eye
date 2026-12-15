"""Command line for shiplog: `python3 -m shiplog.cli <command>`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import changelog, deploycfg, semver

ROOT = Path.cwd()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="shiplog", description="A small command line tool that reads CHANGELOG.md and plans deploys.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("unreleased", help="print the unreleased changelog entries")
    bump = sub.add_parser("bump", help="print the version after a bump")
    bump.add_argument("version")
    bump.add_argument("part", choices=semver.PARTS)
    plan = sub.add_parser("plan", help="print the deploy commands for a version")
    plan.add_argument("version")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "unreleased":
            entries = changelog.unreleased((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
            for entry in entries:
                print("- " + entry)
            return 0 if entries else 1
        if args.command == "bump":
            print(semver.SemVer.parse(args.version).bump(args.part))
            return 0
        if args.command == "plan":
            cfg = deploycfg.load(ROOT / "deploy" / "release.conf")
            print(deploycfg.describe(cfg))
            for step in deploycfg.plan(cfg, args.version):
                print("  " + step)
            return 0
    except (semver.VersionError, deploycfg.ConfigError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
