"""Opens the SQLite database. The path is passed in; this file reads no settings."""

from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from .tables import Base

IN_MEMORY = ":memory:"


def make_engine(path: str | Path = IN_MEMORY) -> Engine:
    """Connect to the database file, creating its folder if needed.

    Pass ":memory:" for a throwaway database (tests).
    """
    if str(path) == IN_MEMORY:
        return create_engine("sqlite://")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{path}")


def create_tables(engine: Engine) -> None:
    """Create any missing tables. Safe to call every start."""
    Base.metadata.create_all(engine)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Use as `with factory() as session:`; call session.commit() to save."""
    return sessionmaker(engine, expire_on_commit=False)
