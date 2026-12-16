import shutil
from pathlib import Path

import pytest

from unghosted.cli import find_root
from unghosted.modules.settings import Facts, Settings, check, load, setup

REPO = Path(__file__).parents[3]
FACTS = ["Portugal", "Europe/Lisbon", "", ""]
SETTINGS = ["backend", "Python, Go", "mid, senior", "", "Europe", "", ""]


@pytest.fixture
def root(tmp_path):
    shutil.copytree(REPO / "examples", tmp_path / "examples")
    shutil.copy(REPO / ".env.example", tmp_path)
    return tmp_path


def type_in(monkeypatch, answers):
    remaining = iter(answers)
    monkeypatch.setattr("builtins.input", lambda _: next(remaining))


def test_setup_saves_answers(root, monkeypatch):
    type_in(monkeypatch, FACTS + SETTINGS)
    assert setup(root) == 0
    assert load(Facts, root / "private/facts.yaml").minimum_rate_usd_hour is None
    settings = load(Settings, root / "private/settings.yaml")
    assert settings.skills == ["Python", "Go"]
    assert settings.engagement == ["contract"]
    assert (root / ".env").exists()


def test_setup_asks_again_after_a_bad_answer(root, monkeypatch):
    type_in(monkeypatch, ["Portugal", "Nowhere", "", ""] + FACTS + SETTINGS)
    setup(root)
    assert load(Facts, root / "private/facts.yaml").timezone == "Europe/Lisbon"


def test_setup_keeps_existing_files(root, monkeypatch):
    type_in(monkeypatch, FACTS + SETTINGS)
    setup(root)
    (root / ".env").write_text("MINE=1")
    (root / "private/profile.yaml").write_text("name: Me")
    type_in(monkeypatch, [])
    setup(root)
    assert (root / ".env").read_text() == "MINE=1"
    assert (root / "private/profile.yaml").read_text() == "name: Me"


def test_check_rejects_made_up_details_until_replaced(root, monkeypatch, capsys):
    type_in(monkeypatch, FACTS + SETTINGS)
    setup(root)
    assert check(root) == 1
    assert "made-up" in capsys.readouterr().out
    (root / "private/profile.yaml").write_text("name: Me")
    (root / "private/companies.yaml").write_text("companies: []")
    assert check(root) == 0


def test_project_folder_is_found_from_a_subfolder(root, tmp_path_factory):
    (root / "backend").mkdir()
    assert find_root(root / "backend") == root
    assert find_root(tmp_path_factory.mktemp("elsewhere")) is None
