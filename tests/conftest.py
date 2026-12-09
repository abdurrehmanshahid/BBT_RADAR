import os

os.environ["LOCAL_SUMMARIZER_ENABLED"] = "false"
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./data/test_bbt_radar.db"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["RUN_INGESTION_ON_STARTUP"] = "false"
os.environ["CSRF_SECRET"] = "test-secret"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)
    engine.dispose()
    Path("data/test_bbt_radar.db").unlink(missing_ok=True)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
