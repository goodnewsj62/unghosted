"""Types that several modules use."""

from datetime import datetime, timezone

from pydantic import AwareDatetime, BaseModel, ConfigDict, field_validator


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

    @field_validator("posted_at")
    @classmethod
    def in_utc(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(timezone.utc) if value else None
