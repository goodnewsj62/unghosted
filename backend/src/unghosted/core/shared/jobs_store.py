"""Saving jobs, and answering "is this job new?".

A job counts as already seen if any id in [job_id, *merged_ids], with the same
source and board, is stored. Only the discovery step (pipeline) should call this.
"""

from collections import defaultdict
from datetime import datetime
from itertools import batched

from sqlalchemy import select
from sqlalchemy.orm import Session

from .tables import JobIdRow, JobRow
from .types import Job

# SQLite allows a limited number of query variables, so look ids up in chunks.
CHUNK = 500

Key = tuple[str, str, str]  # (source, board, id)


def _keys(job: Job) -> list[Key]:
    return [(job.source, job.board, i) for i in job.all_ids]


def _merge_clashes(jobs: list[Job]) -> list[Job]:
    """Jobs in one batch that share an id are one posting.

    The first stays and takes the ids of the later ones, so afterwards no two
    jobs in the list share an id. Touches no database.
    """
    kept: list[Job] = []
    position: dict[Key, int] = {}  # id -> where its job is in `kept`
    for job in jobs:
        keys = _keys(job)
        found = [position[k] for k in keys if k in position]
        if not found:
            kept.append(job)
            position.update(dict.fromkeys(keys, len(kept) - 1))
            continue
        first = kept[found[0]]
        extra = [k for k in keys if k not in position]
        kept[found[0]] = first.model_copy(
            update={"merged_ids": [*first.merged_ids, *(k[2] for k in extra)]}
        )
        position.update(dict.fromkeys(extra, found[0]))
    return kept


def _stored_row_ids(session: Session, jobs: list[Job]) -> dict[Key, int]:
    """Which of the jobs' ids are stored, and the `jobs` row id that holds each."""
    by_board: defaultdict[tuple[str, str], list[str]] = defaultdict(list)
    for job in jobs:
        by_board[job.source, job.board] += job.all_ids

    found: dict[Key, int] = {}
    for (source, board), ids in by_board.items():
        for chunk in batched(ids, CHUNK):
            rows = session.execute(
                select(JobIdRow.seen_id, JobIdRow.job_row_id).where(
                    JobIdRow.source == source,
                    JobIdRow.board == board,
                    JobIdRow.seen_id.in_(chunk),
                )
            )
            found.update(((source, board, seen_id), row_id) for seen_id, row_id in rows)
    return found


def _absorb(row: JobRow, ids: list[str]) -> None:
    """Let a stored job take over ids it did not have, so they are not new tomorrow."""
    row.ids.extend(JobIdRow(source=row.source, board=row.board, seen_id=i) for i in ids)
    data = dict(row.data)  # a new dict, so SQLAlchemy notices the JSON changed
    data["merged_ids"] = [*data["merged_ids"], *ids]
    row.data = data


def save_jobs(session: Session, jobs: list[Job], now: datetime) -> list[Job]:
    """Save the jobs not seen before and return them. The rest are skipped.

    Jobs already stored are never overwritten, except that they take over ids
    they were missing. Everything is written in one commit: if anything fails,
    nothing is saved and the error is raised.
    """
    if now.tzinfo is None:
        raise ValueError("now must have a timezone")

    jobs = _merge_clashes(jobs)
    stored = _stored_row_ids(session, jobs)
    new: list[Job] = []

    try:
        for job in jobs:
            keys = _keys(job)
            matches = [stored[k] for k in keys if k in stored]
            if not matches:
                new.append(job)
                continue
            missing = [k[2] for k in keys if k not in stored]
            if missing:
                _absorb(session.get(JobRow, matches[0]), missing)
        session.add_all(JobRow.from_job(job, now) for job in new)
        session.commit()
    except BaseException:
        session.rollback()
        raise
    return new


def save_job(session: Session, job: Job, now: datetime) -> bool:
    """Save one job. True if it was new."""
    return bool(save_jobs(session, [job], now))
