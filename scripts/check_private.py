"""Stop personal files and API keys from reaching the public repo.

Checks staged files by default, or every tracked file with --all.
Uses only the standard library so it runs before anything is installed.
"""

import re
import subprocess
import sys
from pathlib import PurePosixPath

KEY_PATTERNS = {
    "Anthropic or OpenAI key": rb"\bsk-[A-Za-z0-9_-]{20,}",
    "GitHub token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "Google API key": rb"\bAIza[A-Za-z0-9_-]{35}",
    "Google OAuth secret": rb"\bGOCSPX-[A-Za-z0-9_-]{20,}",
    "AWS access key": rb"\bAKIA[A-Z0-9]{16}\b",
    "private key": rb"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def path_problem(path: str) -> str | None:
    parts = PurePosixPath(path.lower()).parts
    if parts[0] == "private" and path != "private/README.md":
        return "personal file"
    if parts[-1].startswith(".env") and parts[-1] != ".env.example":
        return "environment file"
    return None


def main() -> int:
    if "--all" in sys.argv[1:]:
        listing = git("ls-files", "-z")
    else:
        listing = git("diff", "--cached", "--name-only", "--diff-filter=d", "--no-renames", "-z")

    problems = []
    for path in filter(None, listing.decode("utf-8", "surrogateescape").split("\0")):
        if reason := path_problem(path):
            problems.append(f"{path}: {reason}")
            continue
        try:
            content = git("show", f":{path}")  # the staged version, not the one on disk
        except subprocess.CalledProcessError:
            problems.append(f"{path}: could not be read, so it was not checked")
            continue
        problems += [f"{path}: looks like a {name}" for name, p in KEY_PATTERNS.items() if re.search(p, content)]

    if problems:
        print("Blocked: these must not be in the public repo.", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        print("Unstage a file with: git restore --staged <file>", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
