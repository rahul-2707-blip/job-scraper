"""Unit tests for scrapers — HTTP calls are mocked so no network needed."""
import json

import pytest

from app.scrapers.hnjobs import HNJobsScraper
from app.scrapers.remoteok import RemoteOKScraper
from app.scrapers.weworkremotely import WeWorkRemotelyScraper

# ---------------------------------------------------------------------------
# RemoteOK
# ---------------------------------------------------------------------------

REMOTEOK_FIXTURE = [
    {"legal": "notice"},  # first element is always skipped
    {
        "id": "42",
        "slug": "python-dev",
        "position": "Senior Python Developer",
        "company": "Acme Corp",
        "url": "https://remoteok.com/remote-jobs/python-dev",
        "tags": ["python", "django"],
        "description": "We are hiring a Python dev.",
        "salary_min": 80000,
        "salary_max": 120000,
        "date": "2024-01-15T10:00:00Z",
    },
]


def test_remoteok_scraper_parses_jobs(mocker):
    mock_resp = mocker.MagicMock()
    mock_resp.json.return_value = REMOTEOK_FIXTURE
    mock_resp.raise_for_status.return_value = None

    mocker.patch("httpx.Client.__enter__", return_value=mocker.MagicMock(get=mocker.MagicMock(return_value=mock_resp)))
    mocker.patch("httpx.Client.__exit__", return_value=False)

    # Patch at the module level so the client used inside scrape() is mocked
    mocker.patch("app.scrapers.remoteok.httpx.Client", return_value=_FakeClient(mock_resp))

    jobs = RemoteOKScraper().scrape()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "remoteok"
    assert job.external_id == "42"
    assert job.title == "Senior Python Developer"
    assert job.company == "Acme Corp"
    assert job.tags == ["python", "django"]
    assert job.salary_min == 80000
    assert job.salary_currency == "USD"
    assert job.posted_at is not None


def test_remoteok_skips_items_without_position(mocker):
    fixture = [{"legal": "notice"}, {"id": "99"}]  # no 'position' key
    mocker.patch("app.scrapers.remoteok.httpx.Client", return_value=_FakeClient(_mock_response(fixture)))

    jobs = RemoteOKScraper().scrape()
    assert jobs == []


# ---------------------------------------------------------------------------
# WeWorkRemotely
# ---------------------------------------------------------------------------

WWR_HTML = """
<html><body>
<section class="jobs">
  <ul>
    <li>
      <a href="/remote-jobs/1-engineer">
        <span class="company">TechCo</span>
        <span class="title">Backend Engineer</span>
        <span class="region">Worldwide</span>
      </a>
    </li>
    <li class="feature"><a href="/featured">Featured Ad</a></li>
  </ul>
</section>
</body></html>
"""


def test_weworkremotely_parses_jobs(mocker):
    mocker.patch("app.scrapers.weworkremotely.httpx.Client", return_value=_FakeClient(_mock_response(WWR_HTML, is_html=True)))

    jobs = WeWorkRemotelyScraper().scrape()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "weworkremotely"
    assert job.title == "Backend Engineer"
    assert job.company == "TechCo"
    assert job.remote is True
    assert "weworkremotely.com" in job.url


def test_weworkremotely_skips_feature_rows(mocker):
    mocker.patch("app.scrapers.weworkremotely.httpx.Client", return_value=_FakeClient(_mock_response(WWR_HTML, is_html=True)))

    jobs = WeWorkRemotelyScraper().scrape()
    # The "Featured Ad" li should be excluded
    assert all(j.title != "Featured Ad" for j in jobs)


# ---------------------------------------------------------------------------
# HN Jobs
# ---------------------------------------------------------------------------

HN_FIXTURE = {
    "hits": [
        {
            "objectID": "12345",
            "title": "Anthropic is hiring ML researchers",
            "url": "https://anthropic.com/careers",
            "created_at": "2024-03-01T09:00:00Z",
        },
        {
            "objectID": "67890",
            "title": "",  # blank title — should be skipped
            "url": None,
            "created_at": None,
        },
    ]
}


def test_hnjobs_parses_and_extracts_company(mocker):
    mocker.patch("app.scrapers.hnjobs.httpx.Client", return_value=_FakeClient(_mock_response(HN_FIXTURE)))

    jobs = HNJobsScraper().scrape()

    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "hackernews"
    assert job.external_id == "12345"
    assert job.company == "Anthropic"
    assert job.posted_at is not None


def test_hnjobs_skips_blank_titles(mocker):
    mocker.patch("app.scrapers.hnjobs.httpx.Client", return_value=_FakeClient(_mock_response(HN_FIXTURE)))

    jobs = HNJobsScraper().scrape()
    assert all(j.title for j in jobs)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _FakeResponse:
    def __init__(self, data, is_html=False):
        self._data = data
        self._is_html = is_html

    def raise_for_status(self):
        pass

    def json(self):
        return self._data

    @property
    def text(self):
        return self._data


class _FakeClient:
    def __init__(self, response):
        self._response = response

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def get(self, *args, **kwargs):
        return self._response


def _mock_response(data, is_html=False):
    return _FakeResponse(data, is_html)
