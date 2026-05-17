from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import JobListResponse, JobRead, ScrapeResult, StatsResponse
from app.scrapers.hnjobs import HNJobsScraper
from app.scrapers.remoteok import RemoteOKScraper
from app.scrapers.weworkremotely import WeWorkRemotelyScraper

router = APIRouter(prefix="/jobs", tags=["jobs"])

SCRAPERS: dict[str, type] = {
    "remoteok": RemoteOKScraper,
    "weworkremotely": WeWorkRemotelyScraper,
    "hackernews": HNJobsScraper,
}


@router.get("", response_model=JobListResponse)
def list_jobs(
    source: str | None = Query(None, description="remoteok | weworkremotely | hackernews"),
    company: str | None = Query(None, description="Partial company name match"),
    remote: bool | None = Query(None),
    search: str | None = Query(None, description="Full-text search in title, company, description"),
    tags: list[str] = Query(default=[], description="Filter by one or more tags"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> JobListResponse:
    total, jobs = crud.get_jobs(
        db,
        source=source,
        company=company,
        remote=remote,
        search=search,
        tags=tags or None,
        limit=limit,
        offset=offset,
    )
    return JobListResponse(total=total, limit=limit, offset=offset, jobs=jobs)


@router.get("/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db)) -> StatsResponse:
    return crud.get_stats(db)


@router.get("/{job_id}", response_model=JobRead)
def get_job(job_id: int, db: Session = Depends(get_db)) -> JobRead:
    job = crud.get_job_by_id(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return job


@router.post("/scrape/{source}", response_model=list[ScrapeResult])
def trigger_scrape(
    source: str,
    db: Session = Depends(get_db),
) -> list[ScrapeResult]:
    """Manually trigger a scrape. Use 'all' to run every source."""
    if source != "all" and source not in SCRAPERS:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown source '{source}'. Valid values: {list(SCRAPERS)} or 'all'",
        )

    targets = list(SCRAPERS.keys()) if source == "all" else [source]
    results = []

    for name in targets:
        try:
            jobs = SCRAPERS[name]().run()
            count = crud.upsert_jobs(db, jobs)
            results.append(ScrapeResult(source=name, jobs_upserted=count, status="ok"))
        except Exception as exc:
            results.append(ScrapeResult(source=name, jobs_upserted=0, status="error", error=str(exc)))

    return results
