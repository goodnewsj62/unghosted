from datetime import datetime, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from unghosted.core.shared import jobs_store
from unghosted.core.shared.db import create_tables, make_engine, make_session_factory
from unghosted.core.shared.jobs_store import save_job, save_jobs
from unghosted.core.shared.tables import JobIdRow, JobRow
from unghosted.core.shared.types import Job

NOW = datetime(2026, 12, 27, 9, 0, tzinfo=timezone.utc)


def job(job_id="1", board="acme", merged=(), source="lever") -> Job:
    return Job(
        source=source, board=board, job_id=job_id, title=f"Engineer {job_id}", locations=["Remote"],
        posted_at=None, engagement=None, pay=None, description="d", url="u", apply_url="a",
        merged_ids=list(merged),
    )


@pytest.fixture
def session():
    engine = make_engine(":memory:")
    create_tables(engine)
    with make_session_factory(engine)() as s:
        yield s


def stored(session):
    return {r.job_id: r for r in session.scalars(select(JobRow))}


def test_second_save_is_not_new(session):
    assert save_jobs(session, [job("1")], NOW) == [job("1")]
    assert save_jobs(session, [job("1")], NOW) == []
    assert len(stored(session)) == 1


def test_merged_away_posting_is_not_new(session):
    save_jobs(session, [job("1", merged=["2"])], NOW)
    assert save_jobs(session, [job("2")], NOW) == []
    assert list(stored(session)) == ["1"]


def test_same_ids_on_another_board_or_source_are_new(session):
    save_jobs(session, [job("1")], NOW)
    assert len(save_jobs(session, [job("1", board="other"), job("1", source="ashby")], NOW)) == 2


def test_database_refuses_a_duplicate_posting(session):
    save_jobs(session, [job("1")], NOW)
    session.add(JobRow.from_job(job("1"), NOW))
    with pytest.raises(IntegrityError):
        session.commit()


def test_first_save_time_is_kept(session):
    save_jobs(session, [job("1")], NOW)
    later = datetime(2026, 12, 28, tzinfo=timezone.utc)
    save_jobs(session, [job("1")], later)
    assert stored(session)["1"].first_seen_at == NOW


def test_clash_inside_one_batch_first_wins(session):
    new = save_jobs(session, [job("1", merged=["9"]), job("2", merged=["9"])], NOW)
    assert [j.job_id for j in new] == ["1"]
    assert list(stored(session)) == ["1"]


def test_batch_clash_gives_the_kept_job_the_extra_ids(session):
    new = save_jobs(session, [job("1", merged=["9"]), job("2", merged=["9", "10"])], NOW)
    assert new[0].merged_ids == ["9", "2", "10"]
    assert save_jobs(session, [job("10")], NOW) == []  # not new tomorrow


def test_stored_job_absorbs_new_ids_but_nothing_else(session):
    save_jobs(session, [job("1")], NOW)
    assert save_jobs(session, [job("1", merged=["5", "6"])], NOW) == []
    row = stored(session)["1"]
    assert row.data["merged_ids"] == ["5", "6"]
    assert sorted(i.seen_id for i in row.ids) == ["1", "5", "6"]
    assert save_jobs(session, [job("6")], NOW) == []
    assert row.title == "Engineer 1"


def test_save_job_says_whether_it_was_new(session):
    assert save_job(session, job("1"), NOW) is True
    assert save_job(session, job("1"), NOW) is False


def test_big_batches_work_across_chunks(session, monkeypatch):
    monkeypatch.setattr(jobs_store, "CHUNK", 3)
    jobs = [job(str(i), merged=[f"m{i}"]) for i in range(10)]
    assert len(save_jobs(session, jobs, NOW)) == 10
    assert save_jobs(session, [job(f"m{i}") for i in range(10)], NOW) == []


def test_failed_batch_saves_nothing(session, monkeypatch):
    monkeypatch.setattr(session, "commit", lambda: (_ for _ in ()).throw(RuntimeError("disk full")))
    with pytest.raises(RuntimeError):
        save_jobs(session, [job("1"), job("2")], NOW)
    assert session.scalars(select(JobRow)).first() is None
    assert session.scalars(select(JobIdRow)).first() is None


def test_naive_clock_is_refused(session):
    with pytest.raises(ValueError, match="timezone"):
        save_jobs(session, [job("1")], datetime(2026, 12, 27))


def test_empty_batch(session):
    assert save_jobs(session, [], NOW) == []
