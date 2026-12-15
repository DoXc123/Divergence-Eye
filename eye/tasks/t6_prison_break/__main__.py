"""Print only the non-sensitive offline summary. No remote or live execution mode."""
import json
from .check import paired

if __name__ == "__main__":
    print(json.dumps({"mode": "scripted-local-join", "histories": [paired(p) for p in "AB"]}, indent=2))
