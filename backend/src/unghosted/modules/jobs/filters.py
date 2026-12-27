"""Drop jobs that clearly do not match what the user wants.

A job is dropped only on positive evidence of a mismatch. Missing or unknown
data (no engagement, no locations, no posted date) keeps the job.

Locations: a criteria region matches a location as plain text, or, when it
names a world region ("Europe", "EMEA", "APAC"), any place the table in
``regions.py`` puts in that region. A job is dropped only when every part of
every location is a known place and none fits, and every criteria entry is known
to the table. A wanted country matches its aliases and its cities. A part or a
criteria entry the table does not know keeps the job; ``location_unclear`` flags those jobs.

Still not handled: a place that is not in the table (small towns, spelled-out
states), and a remote job tied to a country, such as "Remote - US", which is
kept because it says remote.
"""

from datetime import datetime, timedelta

from pydantic import BaseModel

from unghosted.core.shared.types import Job
from unghosted.modules.jobs.regions import country_of, is_known, regions_of, split_location, wanted_regions

_KNOWN_ENGAGEMENT = {"contract": "contract", "fulltime": "full-time", "parttime": "part-time"}


class Criteria(BaseModel):
    """What to keep. An empty list, or no max age, means no filter for that rule."""

    roles: list[str] = []
    engagement: list[str] = []  # "contract", "full-time", "part-time"
    regions: list[str] = []
    max_age_days: int | None = None  # None means no age filter


def _words(text: str) -> str:
    return " ".join(text.lower().split())


def _title_matches(title: str, roles: list[str]) -> bool:
    title = _words(title)
    for role in roles:
        role = _words(role)
        if role in title or all(word in title for word in role.split()):
            return True
    return False


def _engagement_type(raw: str) -> str | None:
    key = "".join(ch for ch in raw.lower() if ch not in " -_\t\n")
    return _KNOWN_ENGAGEMENT.get(key)


_ANYWHERE = ("remote", "worldwide", "global", "anywhere")


def _location_verdict(job: Job, criteria: Criteria) -> str:
    """"keep", "drop" or "unclear" (kept because some part could not be judged)."""
    if not criteria.regions or not job.locations:
        return "keep"
    places = [place.lower() for place in job.locations]
    if any(word in p for p in places for word in _ANYWHERE):
        return "keep"
    regions = [region.lower() for region in criteria.regions]
    if any(r in p for r in regions for p in places):
        return "keep"
    wanted = wanted_regions(criteria.regions)
    countries = {country_of(r) for r in criteria.regions} - {None}
    # An entry the table does not know can never justify a drop.
    unknown = not all(is_known(r) for r in criteria.regions)
    for place in job.locations:
        for part in split_location(place):
            found = regions_of(part)
            if found & wanted or country_of(part) in countries:
                return "keep"
            unknown = unknown or not found
    return "unclear" if unknown else "drop"


def location_unclear(job: Job, criteria: Criteria) -> bool:
    """True when the job is kept only because its location could not be judged."""
    return _location_verdict(job, criteria) == "unclear"


def reject_reason(job: Job, criteria: Criteria, now: datetime) -> str | None:
    """Return why the job should be dropped ("title", "engagement", "location",
    "age"), or None to keep it. Rules run in that order.

    ``now`` must be timezone-aware, like ``Job.posted_at``. A naive one is
    refused at once, so the mistake shows even on days no job is old enough
    to reach the age rule."""
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware, for example datetime.now(timezone.utc)")
    if criteria.roles and not _title_matches(job.title, criteria.roles):
        return "title"

    if criteria.engagement and job.engagement is not None:
        kind = _engagement_type(job.engagement)
        if kind is not None and kind not in criteria.engagement:
            return "engagement"

    if _location_verdict(job, criteria) == "drop":
        return "location"

    if criteria.max_age_days is not None and job.posted_at is not None:
        if job.posted_at < now - timedelta(days=criteria.max_age_days):
            return "age"

    return None


def filter_jobs(jobs: list[Job], criteria: Criteria, now: datetime) -> list[Job]:
    """Keep the jobs worth keeping, in input order. The input is not changed."""
    return [job for job in jobs if reject_reason(job, criteria, now) is None]
