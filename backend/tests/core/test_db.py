from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from unghosted.core.shared.db import create_tables, make_engine, make_session_factory
from unghosted.core.shared.tables import JobIdRow, JobRow, TaskRow
from unghosted.core.shared.types import Engagement, Job, Pay

NOW = datetime(2026, 12, 27, 9, 30, tzinfo=timezone.utc)


def a_job(job_id="1") -> Job:
    return Job(
        source="lever", board="acme", job_id=job_id, title="Engineer",
        locations=["Lagos", "Remote"], posted_at=NOW - timedelta(days=2),
        engagement="Contract", pay=Pay(min=50, max=70, currency="USD", interval="hour"),
        description="Build things.", url="https://x/1", apply_url="https://x/1/apply",
        merged_ids=["2", "3"],
    )


def open_db(path):
    engine = make_engine(path)
    create_tables(engine)
    return make_session_factory(engine)


def test_job_survives_reopening_the_file(tmp_path):
    path = tmp_path / "sub" / "unghosted.db"
    job = a_job()
    with open_db(path)() as session:
        session.add(JobRow.from_job(job, NOW))
        session.commit()

    with open_db(path)() as session:  # a fresh engine on the same file
        row = session.scalars(select(JobRow)).one()
        assert row.to_job() == job
        assert row.first_seen_at == NOW
        assert row.first_seen_at.tzinfo is not None


def test_same_posting_cannot_be_stored_twice():
    with open_db(":memory:")() as session:
        for _ in range(2):
            session.add(JobRow.from_job(a_job(), NOW))
        with pytest.raises(IntegrityError):
            session.commit()


def test_time_is_stored_as_utc():
    plus_two = timezone(timedelta(hours=2))
    with open_db(":memory:")() as session:
        session.add(TaskRow(kind="discover", run_at=NOW.astimezone(plus_two), created_at=NOW))
        session.commit()
        task = session.scalars(select(TaskRow)).one()
        assert task.run_at == NOW and task.run_at.utcoffset() == timedelta(0)


def test_naive_time_is_refused():
    with open_db(":memory:")() as session:
        session.add(TaskRow(kind="discover", run_at=datetime(2026, 12, 27), created_at=NOW))
        with pytest.raises(Exception, match="timezone"):
            session.commit()


def test_task_defaults():
    with open_db(":memory:")() as session:
        session.add(TaskRow(kind="discover", run_at=NOW, created_at=NOW))
        session.commit()
        task = session.scalars(select(TaskRow)).one()
        assert (task.state, task.attempts, task.error, task.payload) == ("queued", 0, None, {})


def test_search_columns_match_the_job():
    job = a_job()
    with open_db(":memory:")() as session:
        session.add(JobRow.from_job(job, NOW))
        session.commit()
        found = session.scalars(
            select(JobRow).where(JobRow.engagement == Engagement.CONTRACT, JobRow.posted_at > NOW - timedelta(days=5))
        ).one()
        assert (found.title, found.posted_at) == (job.title, job.posted_at)
        assert found.engagement is Engagement.CONTRACT  # normalized; the raw "Contract" stays in data
        assert found.data["engagement"] == "Contract"
        assert session.scalars(select(JobRow).where(JobRow.engagement == Engagement.FULL_TIME)).first() is None


def test_a_merged_id_finds_its_job():
    with open_db(":memory:")() as session:
        session.add(JobRow.from_job(a_job(), NOW))
        session.commit()
        row = session.scalars(
            select(JobRow).join(JobIdRow).where(
                JobIdRow.source == "lever", JobIdRow.board == "acme", JobIdRow.seen_id == "3")
        ).one()
        assert row.job_id == "1"
        assert sorted(i.seen_id for i in row.ids) == ["1", "2", "3"]


def test_an_id_cannot_belong_to_two_jobs():
    with open_db(":memory:")() as session:
        session.add(JobRow.from_job(a_job("1"), NOW))  # also holds merged ids 2 and 3
        session.add(JobRow.from_job(a_job("3").model_copy(update={"merged_ids": []}), NOW))
        with pytest.raises(IntegrityError):
            session.commit()


def test_deleting_a_job_deletes_its_ids():
    with open_db(":memory:")() as session:
        session.add(JobRow.from_job(a_job(), NOW))
        session.commit()
        session.delete(session.scalars(select(JobRow)).one())
        session.commit()
        assert session.scalars(select(JobIdRow)).first() is None


def test_engagement_is_stored_as_its_value_and_unknown_is_null():
    with open_db(":memory:")() as session:
        session.add(JobRow.from_job(a_job("1").model_copy(update={"engagement": "Full Time", "merged_ids": []}), NOW))
        session.add(JobRow.from_job(a_job("2").model_copy(update={"engagement": "Intern", "merged_ids": []}), NOW))
        session.add(JobRow.from_job(a_job("3").model_copy(update={"engagement": None, "merged_ids": []}), NOW))
        session.commit()
        raw = dict(session.execute(text("select job_id, engagement from jobs")).all())
        assert raw == {"1": "full-time", "2": None, "3": None}
        assert session.scalars(select(JobRow).where(JobRow.job_id == "2")).one().data["engagement"] == "Intern"


def test_unknown_engagement_is_refused_even_when_written_directly():
    with open_db(":memory:")() as session:
        session.add(JobRow(source="lever", board="acme", job_id="1", first_seen_at=NOW,
                           title="t", engagement="bogus", data={}))
        with pytest.raises(Exception, match="bogus"):
            session.commit()
