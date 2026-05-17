import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import engine
from app.models import Base
from app.api.jobs import router as jobs_router
from app.scheduler import create_scheduler

logging.basicConfig(level=getattr(logging, settings.log_level.upper()))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ready")

    scheduler = create_scheduler()
    scheduler.start()
    logger.info("Scheduler started — running every %d hours", settings.scrape_interval_hours)

    yield

    scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")


app = FastAPI(
    title="Job Scraper API",
    description="Aggregates remote job listings from RemoteOK, WeWorkRemotely, and HackerNews.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(jobs_router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok"}
