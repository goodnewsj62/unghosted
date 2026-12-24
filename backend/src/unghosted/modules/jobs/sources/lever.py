"""Lever job boards. Guide: docs/learning/01-lever-fetcher.md"""

import logging
from datetime import datetime, timezone

import httpx

from ....core.shared.types import Job, Pay
from ..text import html_to_text
from .types import LeverPosting

log = logging.getLogger(__name__)

API = "https://api.lever.co/v0/postings"


def convert_posting_to_job(board: str, post: LeverPosting) -> Job:
    cats = post.categories
    pay = Pay(**post.salary_range.model_dump()) if post.salary_range else None
    locations = cats.all_locations or ([cats.location] if cats.location else [])

    parts = [post.description_plain]
    for section in post.lists:
        parts += [section.text, html_to_text(section.content)]
    parts.append(post.additional_plain)
    description = "\n\n".join(part.strip() for part in parts if part.strip())

    return Job(
        source="lever",
        board=board,
        job_id=post.id,
        title=post.text,
        locations=locations,
        # createdAt is Unix time in milliseconds, in UTC.
        posted_at=datetime.fromtimestamp(post.created_at / 1000, tz=timezone.utc),
        engagement=cats.commitment,
        pay=pay,
        description=description,
        url=post.hosted_url,
        apply_url=post.apply_url,
    )


def parse(board: str, postings: list[dict]) -> list[Job]:
    """Turn Lever's postings into jobs. No network access here."""
    jobs = []
    for posting in postings:
        try:
            jobs.append(convert_posting_to_job(board, LeverPosting.model_validate(posting)))
        except (ValueError, OverflowError, OSError):  # includes pydantic's ValidationError
            # One bad posting must not hide the board's other jobs.
            log.warning("Skipped a malformed Lever posting on %s (id %s)", board, posting.get("id"))
    return jobs


def fetch(client: httpx.Client, board: str) -> list[Job]:
    """Download every open posting for one company and parse it."""
    res = client.get(f"{API}/{board}", params={"mode": "json"})
    res.raise_for_status()
    return parse(board, res.json())
