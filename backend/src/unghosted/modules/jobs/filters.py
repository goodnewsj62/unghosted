"""Drop jobs that clearly do not match what the user wants.

A job is dropped only on positive evidence of a mismatch. Missing or unknown
data (no engagement, no locations, no posted date) keeps the job.

Known limit: locations are matched as plain substrings, so a city is not mapped
to its country. The pipeline should put both countries and cities in
``Criteria.regions``.
"""

from datetime import datetime, timedelta

from pydantic import BaseModel

from unghosted.core.shared.types import Job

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

    if criteria.regions and job.locations:
        places = [place.lower() for place in job.locations]
        regions = [region.lower() for region in criteria.regions]
        if not any("remote" in p or any(r in p for r in regions) for p in places):
            return "location"

    if criteria.max_age_days is not None and job.posted_at is not None:
        if job.posted_at < now - timedelta(days=criteria.max_age_days):
            return "age"

    return None


def filter_jobs(jobs: list[Job], criteria: Criteria, now: datetime) -> list[Job]:
    """Keep the jobs worth keeping, in input order. The input is not changed."""
    return [job for job in jobs if reject_reason(job, criteria, now) is None]
