from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import Job
from app.schemas import JobCreate, StatsResponse


def upsert_jobs(db: Session, jobs: list[JobCreate]) -> int:
    """Insert or update jobs. Returns the number of rows processed."""
    if not jobs:
        return 0

    data = [j.model_dump() for j in jobs]
    stmt = pg_insert(Job).values(data)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_source_external_id",
        set_={
            "title": stmt.excluded.title,
            "company": stmt.excluded.company,
            "location": stmt.excluded.location,
            "url": stmt.excluded.url,
            "tags": stmt.excluded.tags,
            "description": stmt.excluded.description,
            "salary_min": stmt.excluded.salary_min,
            "salary_max": stmt.excluded.salary_max,
            "scraped_at": func.now(),
        },
    )
    db.execute(stmt)
    db.commit()
    return len(data)


def get_jobs(
    db: Session,
    source: str | None = None,
    company: str | None = None,
    remote: bool | None = None,
    search: str | None = None,
    tags: list[str] | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[int, list[Job]]:
    q = select(Job)

    if source:
        q = q.where(Job.source == source)
    if company:
        q = q.where(Job.company.ilike(f"%{company}%"))
    if remote is not None:
        q = q.where(Job.remote == remote)
    if search:
        q = q.where(
            or_(
                Job.title.ilike(f"%{search}%"),
                Job.company.ilike(f"%{search}%"),
                Job.description.ilike(f"%{search}%"),
            )
        )
    if tags:
        # Every tag in the filter list must appear in the job's tags array
        for tag in tags:
            q = q.where(Job.tags.any(tag))

    total = db.scalar(select(func.count()).select_from(q.subquery()))
    jobs = db.scalars(
        q.order_by(Job.posted_at.desc().nullslast()).limit(limit).offset(offset)
    ).all()

    return total or 0, list(jobs)


def get_job_by_id(db: Session, job_id: int) -> Job | None:
    return db.get(Job, job_id)


def get_stats(db: Session) -> StatsResponse:
    total = db.scalar(select(func.count(Job.id))) or 0

    rows = db.execute(
        select(Job.source, func.count(Job.id)).group_by(Job.source)
    ).all()
    by_source = {row[0]: row[1] for row in rows}

    last_scraped = db.scalar(select(func.max(Job.scraped_at)))

    return StatsResponse(total_jobs=total, by_source=by_source, last_scraped=last_scraped)
