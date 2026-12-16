"""Keeps the module rules in docs/architecture.md true."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).parents[1] / "src" / "unghosted"
LLM_LIBRARIES = {"anthropic", "openai", "pydantic_ai"}


def imports(path: Path, package: Path):
    """Every import in a file as a full dotted name, with relative imports resolved."""
    parent = [package.name, *path.relative_to(package).parent.parts]
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = parent[: len(parent) - node.level + 1] if node.level else []
            name = ".".join([*base, *([node.module] if node.module else [])])
            yield from (f"{name}.{alias.name}" for alias in node.names)


def violations(package: Path) -> list[str]:
    found = []
    for path in sorted(package.rglob("*.py")):
        here = path.relative_to(package).parts
        module = here[1] if here[0] == "modules" and len(here) > 2 else None
        for name in imports(path, package):
            parts = name.split(".")
            problem = None
            if parts[0] in LLM_LIBRARIES and here[:2] != ("core", "shared"):
                problem = "only core/shared may call an LLM"
            elif parts[0] == package.name:
                target = parts[1:]
                other = target[1] if target[:1] == ["modules"] and len(target) > 1 else None
                if module and other and other != module:
                    problem = "modules do not import each other"
                elif module and (target[:1] == ["api"] or target[:2] == ["core", "pipeline"]):
                    problem = "modules do not import the API or the pipeline"
                elif here[:2] == ("core", "shared") and (other or target[:2] == ["core", "pipeline"]):
                    problem = "core/shared does not import modules or the pipeline"
                elif here[0] == "core" and target[:1] == ["api"]:
                    problem = "core does not import the API"
                elif other and other != module and len(target) > 3:
                    problem = "import a module from its package, not from a file inside it"
            if problem:
                found.append(f"{'/'.join(here)} imports {name}: {problem}")
    return found


def test_module_rules():
    assert violations(PACKAGE) == []


def test_rules_catch_mistakes(tmp_path):
    package = tmp_path / "unghosted"
    bad = {
        "modules/leads/a.py": "from ..writing import draft",
        "modules/leads/b.py": "import anthropic",
        "modules/leads/c.py": "from unghosted.core.pipeline import run",
        "core/shared/d.py": "from ...modules.jobs import fetch",
        "core/pipeline/e.py": "from ...modules.jobs.sources.lever import fetch",
    }
    good = {
        "modules/leads/ok.py": "from ...core.shared import database\nfrom .contacts import find",
        "core/shared/ok.py": "import openai",
        "core/pipeline/ok.py": "from ...modules.jobs import fetch",
        "api/ok.py": "from ..modules.jobs import fetch",
    }
    for name, code in (bad | good).items():
        path = package / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code)
    assert sorted(v.split(" ")[0] for v in violations(package)) == sorted(bad)
