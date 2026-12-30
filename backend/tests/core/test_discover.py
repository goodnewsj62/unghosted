import logging
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest
import yaml
from pydantic import ValidationError
from sqlalchemy import func, select

from unghosted.core.pipeline.steps import discover as step
from unghosted.core.pipeline.steps.discover import Company, Strategy, discover, load_companies, run_discover
from unghosted.core.shared.db import create_tables, make_engine, make_session_factory
from unghosted.core.shared.tables import JobRow
from unghosted.core.shared.types import Job
from unghosted.modules.jobs import Criteria

NOW = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
EXAMPLES = Path(__file__).parents[3] / "examples"
COMPANIES = [
    Company(name="Acme", source=Strategy.LEVER, board="acme"),
    Company(name="Globex", source=Strategy.GREENHOUSE, board="globex"),
    Company(name="Initech", source=Strategy.ASHBY, board="initech"),
]


def job(source, board, job_id, title="Backend Engineer", description=None) -> Job:
    return Job(
        source=source, board=board, job_id=job_id, title=title, locations=["Remote"], posted_at=None,
        engagement=None, pay=None, description=description or f"About {job_id}", url="u", apply_url="a",
    )


@pytest.fixture
def session():
    engine = make_engine(":memory:")
    create_tables(engine)
    with make_session_factory(engine)() as s:
        yield s


def fetchers(monkeypatch, lever=None, greenhouse=None, ashby=None):
    """Replace the three fetchers. Each is a function (client, board) -> jobs, or an exception to raise."""
    for strategy, what in ((Strategy.LEVER, lever), (Strategy.GREENHOUSE, greenhouse), (Strategy.ASHBY, ashby)):
        def fake(client, board, what=what):
            if isinstance(what, Exception):
                raise what
            return list(what or [])
        monkeypatch.setitem(step.job_fetchers, strategy, fake)


def count(session) -> int:
    return session.scalar(select(func.count()).select_from(JobRow))


def test_a_failing_board_is_logged_and_the_rest_are_saved(session, monkeypatch, caplog):
    fetchers(
        monkeypatch,
        lever=[job("lever", "acme", "1")],
        greenhouse=httpx.ConnectError("no route"),
        ashby=[job("ashby", "initech", "9")],
    )
    with caplog.at_level(logging.WARNING):
        result = discover(session, httpx.Client(), COMPANIES, Criteria(), NOW)
    assert (result.new_jobs, result.failed_boards) == (2, 1)
    assert count(session) == 2
    assert "globex" in caplog.text and "no route" in caplog.text


def test_bad_board_data_is_skipped_too(session, monkeypatch):
    try:
        Job.model_validate({})
    except ValidationError as error:
        bad = error
    fetchers(monkeypatch, lever=bad, greenhouse=[job("greenhouse", "globex", "1")])
    result = discover(session, httpx.Client(), COMPANIES, Criteria(), NOW)
    assert (result.new_jobs, result.failed_boards) == (1, 1)


def test_a_bug_in_our_own_code_still_crashes(session, monkeypatch):
    fetchers(monkeypatch, lever=KeyError("oops"))
    with pytest.raises(KeyError):
        discover(session, httpx.Client(), COMPANIES, Criteria(), NOW)


def test_second_run_stores_nothing_new(session, monkeypatch):
    fetchers(monkeypatch, lever=[job("lever", "acme", "1"), job("lever", "acme", "2", title="Backend Dev")])
    assert discover(session, httpx.Client(), COMPANIES, Criteria(), NOW).new_jobs == 2
    assert discover(session, httpx.Client(), COMPANIES, Criteria(), NOW).new_jobs == 0
    assert count(session) == 2


def test_a_posting_merged_away_yesterday_does_not_return(session, monkeypatch):
    twins = [job("lever", "acme", "1", description="Same text"), job("lever", "acme", "2", description="Same text")]
    fetchers(monkeypatch, lever=twins)
    assert discover(session, httpx.Client(), COMPANIES, Criteria(), NOW).new_jobs == 1
    fetchers(monkeypatch, lever=[twins[1]])  # today the board lists only posting 2
    assert discover(session, httpx.Client(), COMPANIES, Criteria(), NOW).new_jobs == 0
    assert count(session) == 1


def test_rejected_jobs_are_not_stored(session, monkeypatch):
    fetchers(monkeypatch, lever=[job("lever", "acme", "1"), job("lever", "acme", "2", title="Pastry Chef")])
    result = discover(session, httpx.Client(), COMPANIES, Criteria(roles=["backend"]), NOW)
    assert result.new_jobs == 1
    assert session.scalars(select(JobRow.title)).all() == ["Backend Engineer"]


def test_examples_companies_file_loads():
    companies = load_companies(EXAMPLES / "companies.yaml")
    assert companies and all(isinstance(c.source, Strategy) for c in companies)


def test_companies_file_problems_are_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_companies(tmp_path / "missing.yaml")
    path = tmp_path / "companies.yaml"
    path.write_text("companies:\n  - {name: A, source: workday, board: a}\n")
    with pytest.raises(ValidationError):
        load_companies(path)


def test_run_from_a_project_folder(tmp_path, monkeypatch):
    private = tmp_path / "private"
    private.mkdir()
    (private / "settings.yaml").write_text((EXAMPLES / "settings.yaml").read_text())
    (private / "companies.yaml").write_text(yaml.safe_dump(
        {"companies": [{"name": "Acme", "source": "lever", "board": "acme"}]}))
    fetchers(monkeypatch, lever=[job("lever", "acme", "1"), job("lever", "acme", "2", title="Pastry Chef")])

    assert run_discover(tmp_path, NOW).new_jobs == 1
    assert (private / "data" / "unghosted.db").exists()
    assert run_discover(tmp_path, NOW).new_jobs == 0  # a new run on the same file


def test_run_fails_when_the_companies_file_is_missing(tmp_path):
    (tmp_path / "private").mkdir()
    (tmp_path / "private" / "settings.yaml").write_text((EXAMPLES / "settings.yaml").read_text())
    with pytest.raises(FileNotFoundError):
        run_discover(tmp_path, NOW)
