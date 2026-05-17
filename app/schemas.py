from datetime import datetime

from pydantic import BaseModel


class JobBase(BaseModel):
    title: str
    company: str | None = None
    location: str | None = None
    url: str
    tags: list[str] = []
    description: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None
    remote: bool = True
    posted_at: datetime | None = None


class JobCreate(JobBase):
    source: str
    external_id: str


class JobRead(JobBase):
    id: int
    source: str
    external_id: str
    scraped_at: datetime

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    jobs: list[JobRead]


class StatsResponse(BaseModel):
    total_jobs: int
    by_source: dict[str, int]
    last_scraped: datetime | None


class ScrapeResult(BaseModel):
    source: str
    jobs_upserted: int
    status: str
    error: str | None = None
