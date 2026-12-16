"""Load the local collector when OpenCode runs the Divergence-Eye plugin."""

import os
from pathlib import Path
import sys

if __name__ == "__main__":
    if not os.environ.get("DIVERGENCE_EYE_WORKSPACE"):
        raise SystemExit(0)
    checkout = Path(os.environ.get("DIVERGENCE_EYE_REPO", "")).expanduser()
    if not checkout.is_absolute() or not (checkout / "eye" / "opencode_watch.py").is_file():
        print("Divergence Eye requires DIVERGENCE_EYE_REPO to point to its checkout.", file=sys.stderr)
        raise SystemExit(1)
    sys.path.insert(0, str(checkout))
    from eye.opencode_watch import main

    raise SystemExit(main())
