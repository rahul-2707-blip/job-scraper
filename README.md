# Job Scraper API

Scrapes remote job listings from **RemoteOK**, **WeWorkRemotely**, and **HackerNews**, stores them in Postgres, and exposes a filtered REST API. Runs on a configurable schedule.

## Stack

| Layer | Tech |
|-------|------|
| Scraping | `httpx` + `BeautifulSoup` |
| API | `FastAPI` + `Pydantic` |
| Storage | `PostgreSQL` + `SQLAlchemy` |
| Scheduling | `APScheduler` |
| Packaging | `Docker` + `docker-compose` |
| Tests | `pytest` + `pytest-mock` |

## Quick start

```bash
# 1. Copy env file
cp .env.example .env

# 2. Start Postgres + API (builds image on first run)
docker compose up --build

# 3. Trigger a manual scrape
curl -X POST http://localhost:8000/jobs/scrape/all

# 4. Query jobs
curl "http://localhost:8000/jobs?search=python&limit=10"
```

API docs auto-generated at http://localhost:8000/docs

## Running locally (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Edit .env to point at your local Postgres
uvicorn app.main:app --reload
```

## Running tests

```bash
# Requires docker-compose DB to be up (creates test_jobs_db automatically)
pytest -v
```

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/jobs` | List jobs with filters (`source`, `company`, `remote`, `search`, `tags`, `limit`, `offset`) |
| GET | `/jobs/{id}` | Get a single job |
| GET | `/jobs/stats` | Count by source, last scraped timestamp |
| POST | `/jobs/scrape/{source}` | Trigger scrape for one source or `all` |
| GET | `/health` | Health check |

## Project structure

```
app/
├── main.py          # FastAPI app + lifespan (scheduler start/stop)
├── config.py        # Pydantic-settings env config
├── database.py      # SQLAlchemy engine + session factory
├── models.py        # ORM model (jobs table, indexes, unique constraint)
├── schemas.py       # Pydantic I/O schemas
├── crud.py          # DB operations: upsert, query, stats
├── scheduler.py     # APScheduler background job
├── scrapers/
│   ├── base.py      # Abstract base class
│   ├── remoteok.py  # JSON API scraper
│   ├── weworkremotely.py  # HTML scraper (BeautifulSoup)
│   └── hnjobs.py   # Algolia API scraper
└── api/
    └── jobs.py      # FastAPI router + endpoints
tests/
├── conftest.py      # Fixtures: test engine, db session, TestClient
├── test_scrapers.py # Unit tests (mocked HTTP)
├── test_crud.py     # Integration tests (real Postgres)
└── test_api.py      # HTTP-level API tests
```
