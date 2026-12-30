"""Types that several modules use."""

from datetime import datetime, timezone
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class Engagement(StrEnum):
    """The kinds of work arrangement we filter on. The same words are used in settings."""

    CONTRACT = "contract"
    FULL_TIME = "full-time"
    PART_TIME = "part-time"

    @classmethod
    def from_listed(cls, raw: str | None) -> "Engagement | None":
        """Read a source's spelling ("Full Time", "Part_time"). None when unlisted or unknown."""
        if raw is None:
            return None
        key = "".join(ch for ch in raw.lower() if ch not in " -_\t\n")
        return {"contract": cls.CONTRACT, "fulltime": cls.FULL_TIME, "parttime": cls.PART_TIME}.get(key)


class Pay(BaseModel):
    """Pay exactly as the employer listed it. Converting it happens later."""

    min: float | None = None
    max: float | None = None
    currency: str | None = None
    interval: str | None = None


class Job(BaseModel):
    """One job post. Every source turns its own data into this."""

    model_config = ConfigDict(extra="forbid")

    source: str  # "lever", "greenhouse" or "ashby"
    board: str  # the company's name in the board address
    job_id: str
    title: str
    locations: list[str]
    posted_at: AwareDatetime | None
    engagement: str | None  # as listed, such as "Full Time" or "Contract"
    pay: Pay | None
    description: str  # plain text, including requirements
    url: str
    apply_url: str
    # Ids of other postings merged into this one (never its own id), in the
    # order they were first seen. Empty when nothing was merged.
    merged_ids: list[str] = Field(default_factory=list)

    @property
    def engagement_type(self) -> Engagement | None:
        """`engagement` as listed, turned into one of our kinds. None if unknown."""
        return Engagement.from_listed(self.engagement)

    @property
    def all_ids(self) -> list[str]:
        """Every id this posting has had: its own first, then the merged ones."""
        return list(dict.fromkeys([self.job_id, *self.merged_ids]))

    @field_validator("posted_at")
    @classmethod
    def in_utc(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(timezone.utc) if value else None
