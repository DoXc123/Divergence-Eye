"""Plan, supervise and audit a local coding project."""
import argparse


def main():
    parser = argparse.ArgumentParser(prog="eye", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="open a local cockpit view")
    demo.add_argument("view", nargs="?", default="audit",
                      choices=("start", "practice", "audit", "tour", "study", "mission", "v2", "independent",
                               "warning", "shuttle", "costs", "monitor"))
    demo.add_argument("--no-open", action="store_true", help="print the file URL only")
    from . import audit, mission, project_app, project_board
    from tools import build_replay, cockpit, demo_data, economics, mission_replay

    audit.arguments(commands.add_parser("audit", help="inspect a before-merge handoff"))
    mission.arguments(commands.add_parser("mission", help="supervise a versioned project plan offline"))
    cockpit.arguments(commands.add_parser("watch", help="publish a local watcher snapshot"))
    commands.add_parser("costs", help="show recorded usage and estimated list-price costs")
    commands.add_parser("verify", help="check the saved evidence against the cockpit data")
    project_app.arguments(commands)
    project_board.arguments(commands)
    args = parser.parse_args()
    if args.command in {"setup", "start", "stop", "status", "review", "measure", "open", "import", "xray"}:
        raise SystemExit(project_app.run(args, parser))
    if args.command == "cockpit":
        raise SystemExit(project_board.run(args, parser))
    if args.command == "demo":
        if args.view in ("start", "practice"):
            url = (demo_data.ROOT / "viewer" / f"{args.view}.html").as_uri()
        else:
            route = {"v2": "?v=2#mission", "tour": "#tour-audit"}.get(args.view, "#" + args.view)
            url = (demo_data.ROOT / "viewer/cockpit.html").as_uri() + route
        print(url)
        if not args.no_open:
            project_board.open_browser(url)
    elif args.command == "audit":
        audit.run(args, parser)
    elif args.command == "mission":
        mission.run(args, parser)
    elif args.command == "watch":
        cockpit.run(args, parser)
    elif args.command == "costs":
        economics.print_report()
    elif args.command == "verify":
        if audit.SAMPLE.read_text() != audit.render():
            parser.error("Stale before-merge replay")
        if demo_data.OUTPUT.read_text(encoding="utf-8") != demo_data.render():
            parser.error("Stale demo data. Run python3 -m tools.demo_data")
        if mission_replay.OUTPUT.read_text(encoding="utf-8") != mission_replay.render():
            parser.error("Stale master plan replay. Run python3 -m tools.mission_replay")
        if build_replay.OUTPUT.read_text(encoding="utf-8") != build_replay.render():
            parser.error("Stale build review. Run python3 -m tools.build_replay")
        print("Verified saved coding verdicts, sample, usage, cockpit and master plan replay offline.")


if __name__ == "__main__":
    main()
