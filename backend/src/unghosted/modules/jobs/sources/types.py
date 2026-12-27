from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class LeverList(BaseModel):
    text: str
    content: str  # HTML


class LeverCategories(BaseModel):
    commitment: str | None = None
    department: str | None = None
    location: str | None = None
    team: str | None = None
    all_locations: list[str] = Field(default_factory=list, alias="allLocations")


class LeverSalaryRange(BaseModel):
    min: float | None = None
    max: float | None = None
    currency: str | None = None
    interval: str | None = None  # e.g. "per-hour-wage"


class LeverPosting(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    text: str  # the job title
    categories: LeverCategories
    created_at: int = Field(alias="createdAt")  # milliseconds since 1970
    hosted_url: str = Field(alias="hostedUrl")
    apply_url: str = Field(alias="applyUrl")

    description: str = ""
    description_plain: str = Field("", alias="descriptionPlain")
    description_body: str = Field("", alias="descriptionBody")
    description_body_plain: str = Field("", alias="descriptionBodyPlain")
    opening: str = ""
    opening_plain: str = Field("", alias="openingPlain")
    additional: str = ""
    additional_plain: str = Field("", alias="additionalPlain")
    lists: list[LeverList] = Field(default_factory=list)

    country: str | None = None
    workplace_type: str | None = Field(None, alias="workplaceType")
    salary_range: LeverSalaryRange | None = Field(None, alias="salaryRange")


# Ashby


class AshbyLocation(BaseModel):
    location: str


class AshbyCompensationComponent(BaseModel):
    compensation_type: str = Field(alias="compensationType")  # "Salary", "Bonus", ...
    interval: str | None = None  # e.g. "1 YEAR", "1 HOUR", "NONE"
    currency_code: str | None = Field(None, alias="currencyCode")
    min_value: float | None = Field(None, alias="minValue")
    max_value: float | None = Field(None, alias="maxValue")


class AshbyCompensation(BaseModel):
    summary_components: list[AshbyCompensationComponent] = Field(
        default_factory=list, alias="summaryComponents"
    )


class AshbyPosting(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    id: str
    title: str
    location: str | None = None
    secondary_locations: list[AshbyLocation] = Field(default_factory=list, alias="secondaryLocations")
    published_at: str | None = Field(None, alias="publishedAt")  # ISO 8601 with offset
    is_listed: bool = Field(True, alias="isListed")
    workplace_type: str | None = Field(None, alias="workplaceType")  # Remote, Hybrid, OnSite or null
    employment_type: str | None = Field(None, alias="employmentType")  # FullTime, Intern, ...
    job_url: str = Field(alias="jobUrl")
    apply_url: str = Field(alias="applyUrl")
    description_html: str = Field("", alias="descriptionHtml")
    description_plain: str = Field("", alias="descriptionPlain")
    compensation: AshbyCompensation | None = None


class GreenhouseLocation(BaseModel):
    name: str = ""  # e.g. "San Francisco, CA | New York City, NY"


class GreenhousePosting(BaseModel):
    """One job from boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true."""

    model_config = ConfigDict(extra="ignore")

    id: int
    title: str
    absolute_url: str
    location: GreenhouseLocation = Field(default_factory=GreenhouseLocation)
    first_published: AwareDatetime | None = None  # ISO 8601 with offset, e.g. -05:00
    content: str = ""  # HTML, escaped once (&lt;p&gt;)
