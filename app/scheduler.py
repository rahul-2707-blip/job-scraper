import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings
from app.database import SessionLocal
from app import crud
from app.scrapers.hnjobs import HNJobsScraper
from app.scrapers.remoteok import RemoteOKScraper
from app.scrapers.weworkremotely import WeWorkRemotelyScraper

logger = logging.getLogger(__name__)

ALL_SCRAPERS = [RemoteOKScraper, WeWorkRemotelyScraper, HNJobsScraper]


def run_all_scrapers() -> None:
    db = SessionLocal()
    try:
        for scraper_cls in ALL_SCRAPERS:
            scraper = scraper_cls()
            try:
                jobs = scraper.run()
                count = crud.upsert_jobs(db, jobs)
                logger.info("[%s] upserted %d jobs", scraper.source_name, count)
            except Exception as exc:
                logger.error("[%s] failed: %s", scraper.source_name, exc)
    finally:
        db.close()


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        run_all_scrapers,
        trigger=IntervalTrigger(hours=settings.scrape_interval_hours),
        id="scrape_all",
        replace_existing=True,
        misfire_grace_time=300,
    )
    return scheduler
