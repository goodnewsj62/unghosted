from datetime import datetime, timedelta, timezone

import pytest

from unghosted.core.shared.types import Job
from unghosted.modules.jobs.filters import Criteria, filter_jobs, reject_reason

NOW = datetime(2026, 6, 30, 12, 0, tzinfo=timezone.utc)


def make(job_id="1", **fields) -> Job:
    values = dict(
        source="ashby",
        board="acme",
        job_id=job_id,
        title="Senior Data Analyst",
        locations=["Lagos"],
        posted_at=NOW - timedelta(days=3),
        engagement="Contract",
        pay=None,
        description="Analyse things.",
        url=f"https://example.com/{job_id}",
        apply_url=f"https://example.com/{job_id}/apply",
    )
    values.update(fields)
    return Job(**values)


def reason(job, **criteria):
    return reject_reason(job, Criteria(**criteria), NOW)


# title
def test_title_phrase_match_ignores_case_and_spacing():
    assert reason(make(title="Senior  DATA\tAnalyst"), roles=["data analyst"]) is None


def test_title_all_words_in_any_order():
    assert reason(make(title="Analyst, Data (Senior)"), roles=["data analyst"]) is None


def test_title_any_role_is_enough():
    assert reason(make(), roles=["chef", "analyst"]) is None


def test_title_no_match_drops():
    assert reason(make(), roles=["chef", "data scientist"]) == "title"


def test_title_empty_roles_means_no_filter():
    assert reason(make(title="Chef"), roles=[]) is None


# engagement
@pytest.mark.parametrize(
    "raw", ["Contract", "contract", "Full Time", "Full-time", "FullTime", "full_time", "Part Time", "PartTime"]
)
def test_engagement_spellings_from_every_source(raw):
    # Lever text, Ashby enum names and lower-case variants all map to a known type
    wanted = {"contract": "contract", "fulltime": "full-time", "parttime": "part-time"}
    key = "".join(c for c in raw.lower() if c not in " -_")
    assert reason(make(engagement=raw), engagement=[wanted[key]]) is None
    others = [v for v in wanted.values() if v != wanted[key]]
    assert reason(make(engagement=raw), engagement=others) == "engagement"


def test_engagement_wanted_among_several_keeps():
    assert reason(make(engagement="PartTime"), engagement=["contract", "part-time"]) is None


@pytest.mark.parametrize("raw", [None, "Intern", "Temporary", "Seasonal gig", ""])
def test_engagement_unknown_or_missing_keeps(raw):
    assert reason(make(source="greenhouse", engagement=raw), engagement=["contract"]) is None


def test_engagement_empty_list_means_no_filter():
    assert reason(make(engagement="PartTime"), engagement=[]) is None


# location
def test_location_matching_region_keeps_case_insensitively():
    assert reason(make(locations=["Berlin, GERMANY"]), regions=["germany"]) is None


def test_location_any_of_several_locations_may_match():
    assert reason(make(locations=["Paris", "Lagos"]), regions=["nigeria", "lagos"]) is None


def test_location_remote_keeps():
    assert reason(make(locations=["Paris", "Remote - EU"]), regions=["nigeria"]) is None


def test_location_no_match_drops():
    assert reason(make(locations=["Paris", "Berlin"]), regions=["nigeria"]) == "location"


def test_location_none_listed_keeps():
    assert reason(make(locations=[]), regions=["nigeria"]) is None


def test_location_empty_regions_means_no_filter():
    assert reason(make(locations=["Paris"]), regions=[]) is None


# age
def test_age_older_than_limit_drops():
    assert reason(make(posted_at=NOW - timedelta(days=31)), max_age_days=30) == "age"


def test_age_exactly_at_limit_keeps():
    assert reason(make(posted_at=NOW - timedelta(days=30)), max_age_days=30) is None


def test_age_recent_keeps():
    assert reason(make(posted_at=NOW - timedelta(days=1)), max_age_days=30) is None


def test_age_unknown_date_keeps():
    assert reason(make(posted_at=None), max_age_days=30) is None


def test_age_future_date_keeps():
    assert reason(make(posted_at=NOW + timedelta(days=5)), max_age_days=30) is None


def test_age_no_limit_means_no_filter():
    assert reason(make(posted_at=NOW - timedelta(days=900))) is None


# whole criteria
def test_empty_criteria_keeps_everything():
    job = make(title="Chef", engagement="Intern", locations=["Mars"], posted_at=NOW - timedelta(days=999))
    assert reason(job) is None


def test_reason_order_is_title_engagement_location_age():
    job = make(title="Chef", engagement="PartTime", locations=["Paris"], posted_at=NOW - timedelta(days=90))
    criteria = dict(roles=["analyst"], engagement=["contract"], regions=["lagos"], max_age_days=30)
    assert reason(job, **criteria) == "title"
    job = make(engagement="PartTime", locations=["Paris"], posted_at=NOW - timedelta(days=90))
    assert reason(job, **criteria) == "engagement"
    job = make(locations=["Paris"], posted_at=NOW - timedelta(days=90))
    assert reason(job, **criteria) == "location"
    assert reason(make(posted_at=NOW - timedelta(days=90)), **criteria) == "age"
    assert reason(make(), **criteria) is None


def test_filter_jobs_keeps_order_and_does_not_mutate_input():
    jobs = [make("1"), make("2", title="Chef"), make("3"), make("4", engagement="FullTime")]
    before = [job.model_copy(deep=True) for job in jobs]
    result = filter_jobs(jobs, Criteria(roles=["analyst"], engagement=["contract"]), NOW)
    assert [job.job_id for job in result] == ["1", "3"]
    assert len(jobs) == 4
    assert jobs == before
    assert result is not jobs


def test_naive_now_is_refused_even_when_no_age_rule_applies():
    naive = datetime(2026, 6, 30, 12, 0)
    with pytest.raises(ValueError, match="timezone-aware"):
        reject_reason(make(), Criteria(), naive)
    with pytest.raises(ValueError, match="timezone-aware"):
        filter_jobs([make()], Criteria(max_age_days=30), naive)
