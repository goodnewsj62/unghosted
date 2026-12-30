from pathlib import Path

import pytest
from pydantic import ValidationError

from unghosted.modules.settings import Budget, Facts, Settings, load, save

EXAMPLES = Path(__file__).parents[3] / "examples"


def test_examples_are_valid():
    load(Facts, EXAMPLES / "facts.yaml")
    load(Settings, EXAMPLES / "settings.yaml")


def test_save_and_load_keep_values_and_limit_access(tmp_path):
    settings = load(Settings, EXAMPLES / "settings.yaml")
    path = tmp_path / "settings.yaml"
    save(settings, path)
    assert load(Settings, path) == settings
    assert path.stat().st_mode & 0o077 == 0


@pytest.mark.parametrize(
    "changes",
    [
        {"timezone": "WAT+1"},
        {"country": " "},
        {"minimum_rate_usd_hour": 50, "target_rate_usd_hour": 40},
        {"minimum_rte": 50},
    ],
)
def test_bad_facts_are_rejected(changes):
    with pytest.raises(ValidationError):
        Facts(**{"country": "Portugal", "timezone": "Europe/Lisbon", **changes})


def test_budget_target_cannot_exceed_limit():
    with pytest.raises(ValidationError):
        Budget(target_usd=30, hard_limit_usd=20)


def test_database_defaults_to_private_data(tmp_path):
    settings = load(Settings, EXAMPLES / "settings.yaml")
    bare = settings.model_dump(exclude={"database_path"})
    assert Settings.model_validate(bare).database_file(tmp_path) == tmp_path / "private/data/unghosted.db"
    custom = Settings.model_validate({**bare, "database_path": "/elsewhere/x.db"})
    assert custom.database_file(tmp_path) == Path("/elsewhere/x.db")


def test_schedule_defaults_and_validation():
    settings = load(Settings, EXAMPLES / "settings.yaml")
    assert settings.schedule.daily_at == "07:00"
    bare = settings.model_dump(exclude={"schedule"})
    assert Settings.model_validate(bare).schedule.poll_seconds == 5
    for bad in ("7:00", "25:00", "07:60", "noon"):
        with pytest.raises(ValidationError):
            Settings.model_validate({**bare, "schedule": {"daily_at": bad}})
