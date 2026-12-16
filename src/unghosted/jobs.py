"""The shared job format. Every source turns its own data into a Job."""

from datetime import datetime, timezone
from html.parser import HTMLParser

from pydantic import AwareDatetime, BaseModel, ConfigDict, field_validator


class Pay(BaseModel):
    """Pay exactly as the employer listed it. Converting it happens later."""

    min: float | None = None
    max: float | None = None
    currency: str | None = None
    interval: str | None = None


class Job(BaseModel):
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


class _Text(HTMLParser):
    BLOCKS = {"br", "div", "h1", "h2", "h3", "h4", "li", "p", "ul", "ol"}

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        self.handle_starttag(tag, [])

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(html: str) -> str:
    """Plain text with one line per block and no blank lines."""
    parser = _Text()
    parser.feed(html)
    parser.close()
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    return "\n".join(line for line in lines if line)
