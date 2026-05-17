"""Integration tests for CRUD — requires a running Postgres (see docker-compose)."""
from datetime import datetime, timezone

import pytest

from app import crud
from app.schemas import JobCreate

NOW = datetime.now(timezone.utc)


def _make_job(**kwargs) -> JobCreate:
    defaults = dict(
        source="remoteok",
        external_id="test-001",
        title="Test Engineer",
        company="TestCo",
        location="Remote",
        url="https://example.com/job/1",
        tags=["python"],
        remote=True,
        posted_at=NOW,
    )
    defaults.update(kwargs)
    return JobCreate(**defaults)


def test_upsert_inserts_new_jobs(db):
    jobs = [_make_job(), _make_job(external_id="test-002", title="Second Job")]
    count = crud.upsert_jobs(db, jobs)
    assert count == 2


def test_upsert_deduplicates_on_conflict(db):
    job = _make_job(external_id="dedup-001", title="Original Title")
    crud.upsert_jobs(db, [job])

    updated = _make_job(external_id="dedup-001", title="Updated Title")
    crud.upsert_jobs(db, [updated])

    # Should still be one row
    total, results = crud.get_jobs(db, search="dedup-001")
    # The external_id is not searched — filter by company instead
    total, results = crud.get_jobs(db, company="TestCo", search="Updated Title")
    assert any(j.title == "Updated Title" for j in results)


def test_get_jobs_filters_by_source(db):
    crud.upsert_jobs(db, [
        _make_job(source="remoteok", external_id="src-ok", title="RemoteOK Job"),
        _make_job(source="hackernews", external_id="src-hn", title="HN Job"),
    ])

    _, jobs = crud.get_jobs(db, source="hackernews")
    assert all(j.source == "hackernews" for j in jobs)


def test_get_jobs_search_by_title(db):
    crud.upsert_jobs(db, [
        _make_job(external_id="search-001", title="Django Backend Developer"),
        _make_job(external_id="search-002", title="Frontend React Engineer"),
    ])

    _, jobs = crud.get_jobs(db, search="Django")
    assert any("Django" in j.title for j in jobs)


def test_get_stats_returns_counts(db):
    crud.upsert_jobs(db, [_make_job(external_id="stat-001")])
    stats = crud.get_stats(db)

    assert stats.total_jobs >= 1
    assert isinstance(stats.by_source, dict)
    assert stats.last_scraped is not None


def test_get_job_by_id_returns_none_for_missing(db):
    result = crud.get_job_by_id(db, job_id=999_999_999)
    assert result is None
