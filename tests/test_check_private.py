import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parent.parent


@pytest.fixture
def repo(tmp_path):
    """A throwaway repo with the real ignore rules, hook and script."""
    for name in ("scripts", ".githooks"):
        shutil.copytree(REPO / name, tmp_path / name)
    shutil.copy(REPO / ".gitignore", tmp_path)
    (tmp_path / "private").mkdir()

    def git(*args):
        return subprocess.run(["git", *args], cwd=tmp_path, capture_output=True, text=True)

    git("init", "-q")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    git("config", "commit.gpgsign", "false")
    git("config", "core.hooksPath", ".githooks")
    return tmp_path, git


@pytest.mark.parametrize("path", ["private/facts.yaml", "private/cv/me.pdf", ".env", ".env.local"])
def test_private_files_are_ignored_and_blocked_when_forced(repo, path):
    root, git = repo
    (root / path).parent.mkdir(exist_ok=True)
    (root / path).write_text("secret")
    assert git("check-ignore", path).returncode == 0
    git("add", "-f", path)
    result = git("commit", "-m", "x")
    assert result.returncode != 0
    assert path in result.stderr


def test_key_is_blocked_even_if_removed_from_disk_after_staging(repo):
    root, git = repo
    # Built in two parts so this file does not trip the check itself.
    (root / "notes.md").write_text("sk-" + "ant-api03-" + "a" * 30)
    git("add", "notes.md")
    (root / "notes.md").write_text("clean")
    assert git("commit", "-m", "x").returncode != 0


def test_normal_files_are_allowed(repo):
    root, git = repo
    (root / "private/README.md").write_text("docs")
    (root / ".env.example").write_text("ANTHROPIC_API_KEY=\n")
    git("add", ".")
    result = git("commit", "-m", "x")
    assert result.returncode == 0, result.stderr
    assert "private/README.md" in git("ls-files").stdout
