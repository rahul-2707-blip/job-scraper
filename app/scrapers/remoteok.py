from datetime import datetime

import httpx

from app.schemas import JobCreate
from app.scrapers.base import BaseScraper

API_URL = "https://remoteok.com/api"
HEADERS = {"User-Agent": "JobScraper/1.0 (github.com/leoganesan/job-scraper; educational)"}


class RemoteOKScraper(BaseScraper):
    source_name = "remoteok"

    def scrape(self) -> list[JobCreate]:
        with httpx.Client(timeout=30, headers=HEADERS) as client:
            resp = client.get(API_URL)
            resp.raise_for_status()

        raw = resp.json()
        # First element is a legal notice object — skip it
        jobs = []
        for item in raw[1:]:
            if not isinstance(item, dict) or not item.get("position"):
                continue

            posted_at = self._parse_date(item.get("date"))

            jobs.append(
                JobCreate(
                    source=self.source_name,
                    external_id=str(item.get("id") or item.get("slug", "")),
                    title=item["position"],
                    company=item.get("company"),
                    location="Remote",
                    url=item.get("url") or f"https://remoteok.com/remote-jobs/{item.get('slug', '')}",
                    tags=item.get("tags") or [],
                    description=item.get("description"),
                    salary_min=item.get("salary_min"),
                    salary_max=item.get("salary_max"),
                    salary_currency="USD" if item.get("salary_min") else None,
                    remote=True,
                    posted_at=posted_at,
                )
            )

        return jobs

    @staticmethod
    def _parse_date(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
