import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.scheduler import create_scheduler


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(settings.test_database_url)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(test_engine):
    Session = sessionmaker(bind=test_engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def client(db, monkeypatch):
    # Prevent the real scheduler from starting during tests
    monkeypatch.setattr("app.main.create_scheduler", lambda: _NoopScheduler())

    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


class _NoopScheduler:
    def start(self):
        pass

    def shutdown(self, wait=True):
        pass
