from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from unghosted.core.pipeline.worker import (
    ensure_scheduled, next_daily_run, queue, recover_running, run_one,
)
from unghosted.core.shared.db import create_tables, make_engine, make_session_factory
from unghosted.core.shared.tables import TaskRow, TaskState

NOW = datetime(2026, 12, 29, 7, 0, tzinfo=timezone.utc)
DAY = timedelta(days=1)


def tomorrow(now):
    return now + DAY


@pytest.fixture
def session():
    engine = make_engine(":memory:")
    create_tables(engine)
    with make_session_factory(engine)() as s:
        yield s


def tasks(session, **where):
    return list(session.scalars(select(TaskRow).filter_by(**where).order_by(TaskRow.id)))


def test_a_due_task_runs_once_and_is_done(session):
    calls = []
    queue(session, "fake", NOW - timedelta(minutes=1), NOW, {"n": 1})
    assert run_one(session, {"fake": lambda payload, now: calls.append((payload, now))}, NOW, tomorrow)
    assert calls == [({"n": 1}, NOW)]
    first = tasks(session)[0]
    assert (first.state, first.attempts, first.error) == (TaskState.DONE, 1, None)
    assert run_one(session, {"fake": lambda p, n: calls.append(1)}, NOW, tomorrow) is False  # only tomorrow's is left
    assert len(calls) == 1


def test_a_task_in_the_future_does_not_run(session):
    queue(session, "fake", NOW + timedelta(minutes=1), NOW)
    assert run_one(session, {"fake": lambda p, n: pytest.fail("ran early")}, NOW, tomorrow) is False
    assert tasks(session)[0].state == TaskState.QUEUED


def test_finishing_schedules_exactly_one_run_for_tomorrow(session):
    queue(session, "fake", NOW, NOW, {"n": 1})
    run_one(session, {"fake": lambda p, n: None}, NOW, tomorrow)
    queued = tasks(session, state=TaskState.QUEUED)
    assert [(t.kind, t.run_at, t.payload) for t in queued] == [("fake", NOW + DAY, {"n": 1})]


def test_a_failing_task_is_failed_with_its_error_and_still_schedules_the_next(session):
    def boom(payload, now):
        raise RuntimeError("board exploded")

    queue(session, "fake", NOW, NOW)
    assert run_one(session, {"fake": boom}, NOW, tomorrow) is True
    failed = tasks(session, state=TaskState.FAILED)[0]
    assert failed.error == "RuntimeError: board exploded"
    assert len(tasks(session, state=TaskState.QUEUED)) == 1


def test_an_unknown_kind_fails_instead_of_stopping_the_worker(session):
    queue(session, "mystery", NOW, NOW)
    run_one(session, {}, NOW, tomorrow)
    assert "no handler" in tasks(session, state=TaskState.FAILED)[0].error


def test_a_waiting_run_is_not_duplicated(session):
    queue(session, "fake", NOW, NOW)  # due now
    queue(session, "fake", NOW + DAY, NOW)  # already waiting for tomorrow
    run_one(session, {"fake": lambda p, n: None}, NOW, tomorrow)
    assert len(tasks(session, state=TaskState.QUEUED)) == 1


def test_oldest_due_task_goes_first(session):
    order = []
    queue(session, "b", NOW - timedelta(minutes=1), NOW)
    queue(session, "a", NOW - timedelta(hours=1), NOW)
    handlers = {"a": lambda p, n: order.append("a"), "b": lambda p, n: order.append("b")}
    run_one(session, handlers, NOW, tomorrow)
    run_one(session, handlers, NOW, tomorrow)
    assert order == ["a", "b"]


def test_a_task_left_running_is_queued_again(session):
    queue(session, "fake", NOW, NOW)
    session.commit()
    tasks(session)[0].state = TaskState.RUNNING
    session.commit()
    assert recover_running(session) == 1
    assert tasks(session)[0].state == TaskState.QUEUED


def test_ensure_scheduled_adds_one_run_only_when_none_waits(session):
    ensure_scheduled(session, "fake", NOW, tomorrow)
    ensure_scheduled(session, "fake", NOW, tomorrow)
    assert [t.run_at for t in tasks(session)] == [NOW + DAY]


@pytest.mark.parametrize(
    "now, zone, expected",
    [
        # Lagos is UTC+1 all year: 07:00 there is 06:00 UTC
        (datetime(2026, 12, 29, 5, 0, tzinfo=timezone.utc), "Africa/Lagos", datetime(2026, 12, 29, 6, 0, tzinfo=timezone.utc)),
        (datetime(2026, 12, 29, 6, 0, tzinfo=timezone.utc), "Africa/Lagos", datetime(2026, 12, 30, 6, 0, tzinfo=timezone.utc)),
        (datetime(2026, 12, 29, 23, 0, tzinfo=timezone.utc), "Africa/Lagos", datetime(2026, 12, 30, 6, 0, tzinfo=timezone.utc)),
        # Toronto: UTC-5 in winter, UTC-4 in summer
        (datetime(2026, 12, 29, 0, 0, tzinfo=timezone.utc), "America/Toronto", datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)),
        (datetime(2026, 7, 1, 0, 0, tzinfo=timezone.utc), "America/Toronto", datetime(2026, 7, 1, 11, 0, tzinfo=timezone.utc)),
    ],
)
def test_next_daily_run_follows_the_users_time_zone(now, zone, expected):
    run = next_daily_run(now, "07:00", ZoneInfo(zone))
    assert run == expected and run.utcoffset() == timedelta(0)
