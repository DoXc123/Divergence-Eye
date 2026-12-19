"""Print one pending project advisory for an OpenCode session, if any."""

import os
from pathlib import Path
import sys

if __name__ == "__main__":
    workspace = os.environ.get("DIVERGENCE_EYE_WORKSPACE")
    checkout = Path(os.environ.get("DIVERGENCE_EYE_REPO", "")).expanduser()
    steering = os.environ.get("DIVERGENCE_EYE_PROJECT_STEER") == "1"
    if not steering or not workspace or not checkout.is_absolute() or len(sys.argv) not in (2, 3):
        raise SystemExit(0)
    sys.path.insert(0, str(checkout))
    from eye import project_advice, watch_feed

    lookup = project_advice.after_edit if len(sys.argv) == 3 else project_advice.take
    message = lookup(Path(workspace), watch_feed.state_path(), *sys.argv[1:])
    if message:
        print(message)
