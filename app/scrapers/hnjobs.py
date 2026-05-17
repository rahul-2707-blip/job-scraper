from datetime import datetime

import httpx

from app.schemas import JobCreate
from app.scrapers.base import BaseScraper

ALGOLIA_URL = "https://hn.algolia.com/api/v1/search"
HEADERS = {"User-Agent": "JobScraper/1.0 (educational)"}


class HNJobsScraper(BaseScraper):
    """Scrapes HackerNews job postings via the Algolia search API."""

    source_name = "hackernews"

    def scrape(self) -> list[JobCreate]:
        params = {"tags": "job", "hitsPerPage": 50}

        with httpx.Client(timeout=30, headers=HEADERS) as client:
            resp = client.get(ALGOLIA_URL, params=params)
            resp.raise_for_status()

        jobs = []
        for hit in resp.json().get("hits", []):
            title = hit.get("title", "").strip()
            if not title:
                continue

            url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}"
            posted_at = self._parse_date(hit.get("created_at"))

            jobs.append(
                JobCreate(
                    source=self.source_name,
                    external_id=str(hit.get("objectID", "")),
                    title=title,
                    company=self._extract_company(title),
                    location="Remote / Various",
                    url=url,
                    tags=["hiring"],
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

    @staticmethod
    def _extract_company(title: str) -> str | None:
        """Best-effort: 'Acme Corp is hiring Python engineers' → 'Acme Corp'"""
        for sep in (" is hiring", " - hiring", " | hiring", " (hiring"):
            if sep in title:
                return title.split(sep)[0].strip()
        return None
