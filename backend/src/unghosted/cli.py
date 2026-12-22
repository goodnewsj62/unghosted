"""Command line: `unghosted setup` and `unghosted check`."""

import argparse
import sys
from pathlib import Path

from .modules.settings import check, setup


def find_root(start: Path) -> Path | None:
    """The project folder, from anywhere inside it."""
    for folder in (start, *start.parents):
        if (folder / "examples" / "settings.yaml").exists():
            return folder
    return None


def main() -> int:
    parser = argparse.ArgumentParser(prog="unghosted")
    parser.add_argument("command", choices=["setup", "check"])
    args = parser.parse_args()
    root = find_root(Path.cwd())
    if root is None:
        print("Run this from inside the unghosted project folder.", file=sys.stderr)
        return 2
    try:
        return setup(root) if args.command == "setup" else check(root)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Files already saved are kept.", file=sys.stderr)
        return 130
