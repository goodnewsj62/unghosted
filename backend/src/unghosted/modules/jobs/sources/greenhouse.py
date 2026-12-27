"""Greenhouse job boards. Public API, no key needed."""

import html
import logging
import re

import httpx

from ....core.shared.types import Job
from ..text import html_to_text
from .types import GreenhousePosting

log = logging.getLogger(__name__)

API = "https://boards-api.greenhouse.io/v1/boards"


def convert_posting_to_job(board: str, post: GreenhousePosting) -> Job:
    # Several locations arrive as one string separated by "|" or ";".
    names = (part.strip() for part in re.split(r"[|;]", post.location.name))
    locations = list(dict.fromkeys(name for name in names if name))

    return Job(
        source="greenhouse",
        board=board,
        job_id=str(post.id),
        title=post.title,
        locations=locations,
        posted_at=post.first_published,  # Job converts it to UTC
        engagement=None,  # the list endpoint has no employment type
        pay=None,  # pay is only on the per-job endpoint, with pay_transparency=true
        # content is HTML-escaped, so unescape once to get real HTML.
        description=html_to_text(html.unescape(post.content)),
        url=post.absolute_url,
        apply_url=post.absolute_url,  # the posting page holds the application form
    )


def parse(board: str, postings: list[dict]) -> list[Job]:
    """Turn Greenhouse's postings into jobs. No network access here."""
    jobs = []
    for posting in postings:
        try:
            jobs.append(convert_posting_to_job(board, GreenhousePosting.model_validate(posting)))
        except ValueError:  # includes pydantic's ValidationError
            # One bad posting must not hide the board's other jobs.
            log.warning("Skipped a malformed Greenhouse posting on %s (id %s)", board, posting.get("id"))
    return jobs


def fetch(client: httpx.Client, board: str) -> list[Job]:
    """Download every open posting for one company and parse it."""
    res = client.get(f"{API}/{board}/jobs", params={"content": "true"})
    res.raise_for_status()
    return parse(board, res.json()["jobs"])
