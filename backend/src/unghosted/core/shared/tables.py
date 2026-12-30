"""The database tables.

The `jobs` table belongs to the jobs module in spirit, but modules may not
import each other and the pipeline must write it, so the class lives here.
Only the discovery step (pipeline) writes to it.
"""

from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text, TypeDecorator, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from .types import Engagement, Job


class UTCDateTime(TypeDecorator):
    """A datetime that always goes in and comes out as UTC with a timezone.

    SQLite has no real datetime type and drops the timezone, so we convert on
    the way in and put UTC back on the way out. A naive datetime is refused.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("datetime must have a timezone")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect):
        return value.replace(tzinfo=timezone.utc) if value else None


class TaskState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class Base(DeclarativeBase):
    pass


class JobRow(Base):
    """One stored job.

    `data` is the whole Job as JSON and is the source of truth. The other
    columns are copies made for searching; build a row with `from_job` so they
    always match `data`. If a new filter needs a column, add it and fill it
    again from `data` for every row. Nothing is lost.
    """

    __tablename__ = "jobs"
    # The database refuses a second row for the same posting.
    __table_args__ = (UniqueConstraint("source", "board", "job_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    board: Mapped[str] = mapped_column(String(128))
    job_id: Mapped[str] = mapped_column(String(128))
    first_seen_at: Mapped[datetime] = mapped_column(UTCDateTime)
    title: Mapped[str] = mapped_column(Text)
    # Our kind of engagement (None if unlisted or unknown). The wording as listed
    # is kept in `data`. Stored as the values, such as "full-time".
    engagement: Mapped[Engagement | None] = mapped_column(
        Enum(
            Engagement,
            native_enum=False,
            length=16,
            values_callable=lambda e: [m.value for m in e],
            validate_strings=True,  # a string that is not one of our kinds is refused
        ),
        index=True,
    )
    posted_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    # Job.model_dump(mode="json"); rebuild with Job.model_validate(row.data).
    data: Mapped[dict] = mapped_column(JSON)
    # Every id this job has had: its own and the ones merged into it.
    ids: Mapped[list["JobIdRow"]] = relationship(cascade="all, delete-orphan")

    @classmethod
    def from_job(cls, job: Job, first_seen_at: datetime) -> "JobRow":
        return cls(
            source=job.source,
            board=job.board,
            job_id=job.job_id,
            first_seen_at=first_seen_at,
            title=job.title,
            engagement=job.engagement_type,
            posted_at=job.posted_at,
            data=job.model_dump(mode="json"),
            ids=[JobIdRow(source=job.source, board=job.board, seen_id=i)
                 for i in job.all_ids],
        )

    def to_job(self) -> Job:
        return Job.model_validate(self.data)


class JobIdRow(Base):
    """One id a stored job has had, so "have we seen this id?" is one lookup.

    The unique constraint means an id can belong to only one stored job.
    """

    __tablename__ = "job_ids"
    __table_args__ = (UniqueConstraint("source", "board", "seen_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    job_row_id: Mapped[int] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    source: Mapped[str] = mapped_column(String(32))
    board: Mapped[str] = mapped_column(String(128))
    seen_id: Mapped[str] = mapped_column(String(128))


class TaskRow(Base):
    """One piece of work for the worker."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(64))  # such as "discover"
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    run_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    state: Mapped[TaskState] = mapped_column(
        Enum(TaskState, native_enum=False, length=16, values_callable=lambda e: [m.value for m in e],
             validate_strings=True),
        default=TaskState.QUEUED,
        index=True,
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
