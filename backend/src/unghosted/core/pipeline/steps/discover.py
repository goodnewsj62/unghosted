"""Discovery: fetch every company's open jobs, drop the ones we don't want, save the new ones."""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path

import httpx
import yaml
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy.orm import Session

from unghosted.core.shared.db import create_tables, make_engine, make_session_factory
from unghosted.core.shared.jobs_store import save_jobs
from unghosted.core.shared.types import Job
from unghosted.modules.jobs import Criteria, ashby, dedupe, filter_jobs, greenhouse, lever
from unghosted.modules.settings import Settings, load

from .criteria import criteria_from_settings

log = logging.getLogger(__name__)


class Strategy(StrEnum):
    """The job board services we can read."""

    LEVER = "lever"
    GREENHOUSE = "greenhouse"
    ASHBY = "ashby"


job_fetchers = {
    Strategy.LEVER: lever.fetch,
    Strategy.GREENHOUSE: greenhouse.fetch,
    Strategy.ASHBY: ashby.fetch,
}


class Company(BaseModel):
    name: str
    source: Strategy  # a name that is not one of the above is refused when loading
    board: str


class CompaniesFile(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a typo in the file is reported, not ignored

    is_example: bool = False
    companies: list[Company]


@dataclass
class DiscoverResult:
    new_jobs: int  # saved for the first time
    failed_boards: int  # fetches that failed and were skipped


def load_companies(path: Path) -> list[Company]:
    """Read the companies list. Raises if the file is missing or wrong."""
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return CompaniesFile.model_validate(data).companies


def fetch_all(client: httpx.Client, companies: list[Company]) -> tuple[list[Job], int]:
    """Every company's jobs, and how many companies failed.

    A board that fails is logged and skipped, so one broken board does not stop the rest.
    Only network and bad-data errors are caught; a bug in our own code still crashes.
    """
    jobs: list[Job] = []
    failed = 0
    for company in companies:
        try:
            jobs += job_fetchers[company.source](client, company.board)
        except (httpx.HTTPError, ValidationError) as error:
            log.warning("Skipping %s (%s %s): %s", company.name, company.source, company.board, error)
            failed += 1
    return jobs, failed


def discover(
    session: Session,
    client: httpx.Client,
    companies: list[Company],
    criteria: Criteria,
    now: datetime,
) -> DiscoverResult:
    jobs, failed = fetch_all(client, companies)
    jobs = dedupe(jobs)  # before saving, so merged ids are in place for the seen check
    jobs = filter_jobs(jobs, criteria, now)  # before saving, so rejected jobs are not stored
    new = save_jobs(session, jobs, now)
    log.info("Discovery: %d new jobs, %d boards failed", len(new), failed)
    return DiscoverResult(new_jobs=len(new), failed_boards=failed)


def run_discover(root: Path, now: datetime) -> DiscoverResult:
    """The whole step from the project folder: load the files, open the database, run.

    Raises if it cannot run at all (a missing or invalid settings or companies file).
    """
    settings = load(Settings, root / "private" / "settings.yaml")
    companies = load_companies(root / "private" / "companies.yaml")
    engine = make_engine(settings.database_file(root))
    create_tables(engine)
    timeout = settings.limits.http_timeout_seconds
    with make_session_factory(engine)() as session, httpx.Client(timeout=timeout) as client:
        return discover(session, client, companies, criteria_from_settings(settings), now)
