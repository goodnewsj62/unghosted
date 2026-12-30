import pytest

from unghosted.core.shared.types import Engagement


@pytest.mark.parametrize(
    "listed, kind",
    [
        ("Contract", Engagement.CONTRACT),
        ("contract", Engagement.CONTRACT),
        ("Full Time", Engagement.FULL_TIME),
        ("full-time", Engagement.FULL_TIME),
        ("FullTime", Engagement.FULL_TIME),
        ("Part_time", Engagement.PART_TIME),
        ("Intern", None),
        ("", None),
        (None, None),
    ],
)
def test_listed_spellings(listed, kind):
    assert Engagement.from_listed(listed) is kind
