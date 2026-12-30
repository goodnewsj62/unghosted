"""The worker: takes tasks from the `tasks` table and runs them, one at a time.

ONLY ONE WORKER MAY RUN. There are no locks. Two workers would run the same task twice.

A task that ends, done or failed, schedules the next run of its kind, so a
daily task keeps itself going. A task left "running" by a crash is queued again
on startup, which is safe because tasks can be repeated.
"""

import logging
import time
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from unghosted.core.shared.db import create_tables, make_engine, make_session_factory
from unghosted.core.shared.tables import TaskRow, TaskState
from unghosted.modules.settings import Facts, Settings, load

from .steps.discover import run_discover

log = logging.getLogger(__name__)

Handler = Callable[[dict, datetime], None]  # (payload, now) -> None; raises when the task fails
NextRun = Callable[[datetime], datetime]  # when the next run after `now` should be


def next_daily_run(now: datetime, daily_at: str, zone: ZoneInfo) -> datetime:
    """The next "HH:MM" in the user's time zone that is after `now`, as UTC."""
    hour, minute = map(int, daily_at.split(":"))
    local = now.astimezone(zone)
    run = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if run <= local:
        run = (local + timedelta(days=1)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return run.astimezone(timezone.utc)


def _has_queued(session: Session, kind: str) -> bool:
    return session.scalars(
        select(TaskRow.id).where(TaskRow.kind == kind, TaskRow.state == TaskState.QUEUED).limit(1)
    ).first() is not None


def queue(session: Session, kind: str, run_at: datetime, now: datetime, payload: dict | None = None) -> None:
    session.add(TaskRow(kind=kind, payload=payload or {}, run_at=run_at, created_at=now))


def recover_running(session: Session) -> int:
    """Queue again every task a crash left "running". Returns how many."""
    result = session.execute(
        update(TaskRow).where(TaskRow.state == TaskState.RUNNING).values(state=TaskState.QUEUED)
    )
    session.commit()
    return result.rowcount


def ensure_scheduled(session: Session, kind: str, now: datetime, next_run: NextRun) -> None:
    """Make sure one run of this kind is waiting, so a fresh database starts its daily run."""
    if not _has_queued(session, kind):
        queue(session, kind, next_run(now), now)
        session.commit()


def run_one(session: Session, handlers: dict[str, Handler], now: datetime, next_run: NextRun) -> bool:
    """Run the oldest due task, if any. Returns whether one ran."""
    task = session.scalars(
        select(TaskRow)
        .where(TaskRow.state == TaskState.QUEUED, TaskRow.run_at <= now)
        .order_by(TaskRow.run_at, TaskRow.id)
        .limit(1)
    ).first()
    if task is None:
        return False

    task.state = TaskState.RUNNING
    task.attempts += 1
    session.commit()  # saved before running, so a crash leaves it "running"

    error = None
    try:
        if task.kind not in handlers:
            raise LookupError(f"no handler for task kind {task.kind!r}")
        handlers[task.kind](task.payload, now)
    except Exception as exc:  # one bad run must not stop the worker
        log.exception("Task %s (%s) failed", task.id, task.kind)
        error = f"{type(exc).__name__}: {exc}"

    # One commit: the result and the next run are saved together or not at all.
    task.state = TaskState.FAILED if error else TaskState.DONE
    task.error = error
    if not _has_queued(session, task.kind):  # a run is already waiting, such as one queued by hand
        queue(session, task.kind, next_run(now), now, dict(task.payload))
    session.commit()
    return True


def run_forever(
    session_factory: sessionmaker[Session],
    handlers: dict[str, Handler],
    next_run: NextRun,
    poll_seconds: float = 5,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    with session_factory() as session:
        recovered = recover_running(session)
        if recovered:
            log.warning("Queued %d task(s) again that were left running", recovered)
        for kind in handlers:
            ensure_scheduled(session, kind, datetime.now(timezone.utc), next_run)
        while True:
            if not run_one(session, handlers, datetime.now(timezone.utc), next_run):
                sleep(poll_seconds)


def run_worker(root: Path) -> None:
    """Start the worker for the project folder. Stop it with Ctrl-C."""
    settings = load(Settings, root / "private" / "settings.yaml")
    facts = load(Facts, root / "private" / "facts.yaml")
    zone = ZoneInfo(facts.timezone)
    engine = make_engine(settings.database_file(root))
    create_tables(engine)
    handlers: dict[str, Handler] = {"discover": lambda payload, now: run_discover(root, now)}
    log.info("Worker started. Daily discovery at %s (%s).", settings.schedule.daily_at, facts.timezone)
    run_forever(
        make_session_factory(engine),
        handlers,
        lambda now: next_daily_run(now, settings.schedule.daily_at, zone),
        settings.schedule.poll_seconds,
    )
