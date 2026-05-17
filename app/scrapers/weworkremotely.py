import hashlib

import httpx
from bs4 import BeautifulSoup

from app.schemas import JobCreate
from app.scrapers.base import BaseScraper

CATEGORY_URLS = [
    "https://weworkremotely.com/categories/remote-programming-jobs",
    "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs",
]
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; JobScraper/1.0; educational)",
    "Accept": "text/html,application/xhtml+xml",
}


class WeWorkRemotelyScraper(BaseScraper):
    source_name = "weworkremotely"

    def scrape(self) -> list[JobCreate]:
        jobs: list[JobCreate] = []
        with httpx.Client(timeout=30, headers=HEADERS, follow_redirects=True) as client:
            for url in CATEGORY_URLS:
                try:
                    resp = client.get(url)
                    resp.raise_for_status()
                    jobs.extend(self._parse_page(resp.text))
                except httpx.HTTPError:
                    continue
        return jobs

    def _parse_page(self, html: str) -> list[JobCreate]:
        soup = BeautifulSoup(html, "lxml")
        jobs = []

        for li in soup.select("section.jobs ul li"):
            # Skip divider and feature rows
            classes = li.get("class") or []
            if "feature" in classes or "view-all" in classes:
                continue

            anchor = li.find("a", href=True)
            if not anchor:
                continue

            href = anchor["href"]
            job_url = f"https://weworkremotely.com{href}" if href.startswith("/") else href

            title_el = li.select_one(".title")
            company_el = li.select_one(".company")
            region_el = li.select_one(".region")

            if not title_el:
                continue

            # Stable ID from the URL so re-scraping updates rather than duplicates
            external_id = hashlib.md5(job_url.encode()).hexdigest()

            jobs.append(
                JobCreate(
                    source=self.source_name,
                    external_id=external_id,
                    title=title_el.get_text(strip=True),
                    company=company_el.get_text(strip=True) if company_el else None,
                    location=region_el.get_text(strip=True) if region_el else "Worldwide",
                    url=job_url,
                    tags=[],
                    remote=True,
                )
            )

        return jobs
