"""Lever job boards. Guide: docs/learning/01-lever-fetcher.md"""

import httpx

from ....core.shared.types import Job

API = "https://api.lever.co/v0/postings"


def parse(board: str, postings: list[dict]) -> list[Job]:
    """Turn Lever's postings into jobs. No network access here."""
    raise NotImplementedError("Step 1")


def fetch(client: httpx.Client, board: str) -> list[Job]:
    """Download every open posting for one company and parse it."""
    raise NotImplementedError("Step 2")
