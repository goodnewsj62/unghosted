from pathlib import Path

from unghosted.core.pipeline.steps.criteria import criteria_from_settings
from unghosted.modules.settings import Settings, load

EXAMPLES = Path(__file__).parents[3] / "examples"


def test_each_setting_lands_in_its_criteria_field():
    settings = load(Settings, EXAMPLES / "settings.yaml")
    criteria = criteria_from_settings(settings)
    assert criteria.roles == ["backend", "full-stack"]
    assert criteria.engagement == ["contract", "full-time"]
    assert criteria.regions == ["Europe", "United Kingdom", "Canada"]
    assert criteria.max_age_days == 45


def test_criteria_are_copies():
    settings = load(Settings, EXAMPLES / "settings.yaml")
    criteria = criteria_from_settings(settings)
    criteria.roles.append("data")
    criteria.regions.clear()
    assert settings.roles == ["backend", "full-stack"]
    assert settings.target_regions == ["Europe", "United Kingdom", "Canada"]
