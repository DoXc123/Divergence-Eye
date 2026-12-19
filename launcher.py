"""Start the wheel's private checkout with the same module command as bin/eye."""
import os
from pathlib import Path
import sys


def main():
    root = Path(__file__).resolve().parent
    os.execve(sys.executable, [sys.executable, "-P", "-m", "eye", *sys.argv[1:]],
              dict(os.environ, PYTHONPATH=str(root)))
