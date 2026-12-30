"""Command line: `unghosted setup`, `unghosted check`, `unghosted discover` and `unghosted worker`."""

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from .core.pipeline.steps.discover import run_discover
from .core.pipeline.worker import run_worker
from .modules.settings import check, setup


def find_root(start: Path) -> Path | None:
    """The project folder, from anywhere inside it."""
    for folder in (start, *start.parents):
        if (folder / "examples" / "settings.yaml").exists():
            return folder
    return None


def main() -> int:
    parser = argparse.ArgumentParser(prog="unghosted")
    parser.add_argument("command", choices=["setup", "check", "discover", "worker"])
    args = parser.parse_args()
    root = find_root(Path.cwd())
    if root is None:
        print("Run this from inside the unghosted project folder.", file=sys.stderr)
        return 2
    try:
        if args.command == "worker":
            logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
            run_worker(root)
            return 0
        if args.command == "discover":
            logging.basicConfig(level=logging.INFO, format="%(message)s")
            result = run_discover(root, datetime.now(timezone.utc))
            print(f"{result.new_jobs} new jobs saved, {result.failed_boards} boards failed.")
            return 0
        return setup(root) if args.command == "setup" else check(root)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Files already saved are kept.", file=sys.stderr)
        return 130
