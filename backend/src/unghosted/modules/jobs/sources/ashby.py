"""Ashby job boards."""

import logging
from datetime import datetime

import httpx

from ....core.shared.types import Job, Pay
from ..text import html_to_text
from .types import AshbyPosting

log = logging.getLogger(__name__)

API = "https://api.ashbyhq.com/posting-api/job-board"


def convert_posting_to_job(board: str, post: AshbyPosting) -> Job:
    names = [post.location, *(loc.location for loc in post.secondary_locations)]
    locations = list(dict.fromkeys(name for name in names if name))
    # isRemote is true for most hybrid jobs too, so workplaceType is used instead.
    if post.workplace_type == "Remote" and not any("remote" in x.lower() for x in locations):
        locations.append("Remote")

    pay = None
    if post.compensation:
        # Bonus, equity and commission have no min or max worth keeping here.
        salary = next((c for c in post.compensation.summary_components if c.compensation_type == "Salary"), None)
        if salary:
            pay = Pay(min=salary.min_value, max=salary.max_value, currency=salary.currency_code, interval=salary.interval)

    return Job(
        source="ashby",
        board=board,
        job_id=post.id,
        title=post.title,
        locations=locations,
        posted_at=datetime.fromisoformat(post.published_at) if post.published_at else None,
        engagement=post.employment_type,
        pay=pay,
        description=post.description_plain.strip() or html_to_text(post.description_html),
        url=post.job_url,
        apply_url=post.apply_url,
    )


def parse(board: str, postings: list[dict]) -> list[Job]:
    """Turn Ashby's postings into jobs. No network access here."""
    jobs = []
    for posting in postings:
        try:
            post = AshbyPosting.model_validate(posting)
            if post.is_listed:  # unlisted postings are reachable by link only
                jobs.append(convert_posting_to_job(board, post))
        except ValueError:  # includes pydantic's ValidationError
            # One bad posting must not hide the board's other jobs.
            log.warning("Skipped a malformed Ashby posting on %s (id %s)", board, posting.get("id"))
    return jobs


def fetch(client: httpx.Client, board: str) -> list[Job]:
    """Download every open posting for one company and parse it."""
    res = client.get(f"{API}/{board}", params={"includeCompensation": "true"})
    res.raise_for_status()
    return parse(board, res.json()["jobs"])
