"""Merge repeated postings of one role, such as one post per city."""

import re

from unghosted.core.shared.types import Job

_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)


def _words(text: str) -> str:
    return " ".join(text.split()).lower()


def _key(job: Job) -> tuple[str, str, str, str]:
    description = _words(_URL.sub(" ", job.description))
    return job.source, job.board, _words(job.title), description


def dedupe(jobs: list[Job]) -> list[Job]:
    """Merge jobs with the same source, board, title and description.

    The first job of each group is kept, with the locations of the whole
    group added. The ids of the other jobs in the group (and any they had
    already merged) go in `merged_ids`, never the kept job's own id.
    Near-duplicates are deliberately left alone.
    """
    groups: dict[tuple[str, str, str, str], Job] = {}
    seen: dict[tuple[str, str, str, str], set[str]] = {}
    for job in jobs:
        key = _key(job)
        if key not in groups:
            groups[key] = job.model_copy(update={"locations": [], "merged_ids": []})
            seen[key] = set()
        kept = groups[key]
        for other_id in [job.job_id, *job.merged_ids]:
            if other_id != kept.job_id and other_id not in kept.merged_ids:
                kept.merged_ids.append(other_id)
        for location in job.locations:
            location = " ".join(location.split())
            if location and location.lower() not in seen[key]:
                seen[key].add(location.lower())
                kept.locations.append(location)
    return list(groups.values())
