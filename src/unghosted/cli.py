"""Command line: `unghosted setup` and `unghosted check`."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from pydantic import ValidationError

from .config import Budget, Facts, Settings, load, save

FOLDERS = ("answers", "writing-samples", "cv", "data", "logs", "browser")
COPIED_EXAMPLES = ("profile.yaml", "companies.yaml")


def ask(question: str, default: str = "", optional: bool = False) -> str:
    hint = f" [{default}]" if default else " (optional)" if optional else ""
    while True:
        answer = input(f"{question}{hint}: ").strip() or default
        if answer or optional:
            return answer
        print("  Please enter a value.")


def ask_list(question: str, default: str = "") -> list[str]:
    return [part.strip() for part in ask(question, default).split(",") if part.strip()]


def explain(error: ValidationError) -> str:
    return "\n".join(
        f"  {'.'.join(map(str, e['loc'])) or 'file'}: {e['msg']}" for e in error.errors()
    )


def ask_until_valid(build):
    while True:
        try:
            return build()
        except ValidationError as error:
            print(f"\nSome answers need fixing:\n{explain(error)}\n")


def ask_facts() -> Facts:
    return Facts(
        country=ask("Country you live in"),
        timezone=ask("Time zone, such as Europe/Lisbon"),
        minimum_rate_usd_hour=ask("Minimum hourly rate in USD, kept private", optional=True) or None,
        target_rate_usd_hour=ask("Hourly rate to quote in USD", optional=True) or None,
    )


def ask_settings() -> Settings:
    print("\nSeparate several answers with commas.")
    return Settings(
        roles=ask_list("Roles you want"),
        skills=ask_list("Main skills"),
        seniority=ask_list("Seniority: junior, mid, senior, staff, principal, manager"),
        engagement=ask_list("Engagement, preferred first: contract, full-time, part-time", "contract"),
        target_regions=ask_list("Regions where the companies are"),
        budget=Budget(
            target_usd=ask("Monthly LLM budget target in USD", "10"),
            hard_limit_usd=ask("Monthly LLM hard limit in USD", "20"),
        ),
    )


def setup(root: Path) -> int:
    private = root / "private"
    private.mkdir(exist_ok=True)
    for name in FOLDERS:
        (private / name).mkdir(exist_ok=True)

    # Existing files are always kept.
    for filename, build in (("facts.yaml", ask_facts), ("settings.yaml", ask_settings)):
        path = private / filename
        if path.exists():
            print(f"Keeping private/{filename}")
        else:
            save(ask_until_valid(build), path)
            print(f"Saved private/{filename}")

    copies = [(root / "examples" / n, private / n) for n in COPIED_EXAMPLES]
    for source, target in [*copies, (root / ".env.example", root / ".env")]:
        if not target.exists():
            shutil.copyfile(source, target)
            target.chmod(0o600)
            print(f"Created {target.relative_to(root)}")

    if (root / ".git").exists():
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=root, check=True)
        print("Turned on the check that blocks private files from commits")

    print("\nNext: put your own details in private/profile.yaml and private/companies.yaml,")
    print("then run: unghosted check")
    return 0


def check(root: Path) -> int:
    problems = []
    for filename, model in (("facts.yaml", Facts), ("settings.yaml", Settings)):
        path = root / "private" / filename
        try:
            load(model, path)
        except FileNotFoundError:
            problems.append(f"private/{filename} is missing. Run: unghosted setup")
        except ValidationError as error:
            problems.append(f"private/{filename} has errors:\n{explain(error)}")
        except yaml.YAMLError as error:
            problems.append(f"private/{filename} is not valid YAML: {error}")

    for filename in COPIED_EXAMPLES:
        path = root / "private" / filename
        if not path.exists():
            problems.append(f"private/{filename} is missing. Run: unghosted setup")
            continue
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            problems.append(f"private/{filename} is not valid YAML: {error}")
            continue
        if not isinstance(data, dict):
            problems.append(f"private/{filename} is empty or has the wrong format")
        elif data.get("is_example"):
            problems.append(
                f"private/{filename} still has made-up details. "
                "Replace them, then delete the is_example line"
            )

    for problem in problems:
        print(f"- {problem}")
    if not problems:
        print("Your files are ready.")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="unghosted")
    parser.add_argument("command", choices=["setup", "check"])
    args = parser.parse_args()
    root = Path.cwd()
    if not (root / "examples" / "settings.yaml").exists():
        print("Run this from the unghosted project folder.", file=sys.stderr)
        return 2
    try:
        return setup(root) if args.command == "setup" else check(root)
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Files already saved are kept.", file=sys.stderr)
        return 130
