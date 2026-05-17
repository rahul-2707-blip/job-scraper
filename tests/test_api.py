"""API-layer tests using FastAPI TestClient with an overridden DB session."""
from app import crud
from app.schemas import JobCreate


def _seed_job(db, **kwargs) -> int:
    defaults = dict(
        source="remoteok",
        external_id="api-test-001",
        title="API Test Job",
        company="ApiCo",
        location="Remote",
        url="https://example.com/api-job",
        tags=["fastapi"],
        remote=True,
    )
    defaults.update(kwargs)
    crud.upsert_jobs(db, [JobCreate(**defaults)])
    _, jobs = crud.get_jobs(db, search=defaults["title"])
    return jobs[0].id if jobs else 1


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_list_jobs_returns_paginated_response(client, db):
    _seed_job(db)
    resp = client.get("/jobs?limit=10&offset=0")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "jobs" in data
    assert isinstance(data["jobs"], list)


def test_list_jobs_filter_by_source(client, db):
    _seed_job(db, source="remoteok", external_id="filter-src")
    resp = client.get("/jobs?source=remoteok")
    assert resp.status_code == 200
    jobs = resp.json()["jobs"]
    assert all(j["source"] == "remoteok" for j in jobs)


def test_get_job_by_id_not_found(client):
    resp = client.get("/jobs/999999999")
    assert resp.status_code == 404


def test_get_job_by_id_found(client, db):
    job_id = _seed_job(db, external_id="by-id-test", title="Findable Job")
    resp = client.get(f"/jobs/{job_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == job_id


def test_stats_endpoint_shape(client):
    resp = client.get("/jobs/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_jobs" in data
    assert "by_source" in data


def test_scrape_unknown_source_returns_404(client):
    resp = client.post("/jobs/scrape/nonexistent")
    assert resp.status_code == 404
