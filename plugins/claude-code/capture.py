"""Claude Code entry point for running the plugin from the project checkout."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from eye.claude_watch import main

if __name__ == "__main__":
    raise SystemExit(main())
