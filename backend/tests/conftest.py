import os
import tempfile

_TEST_UPLOAD_DIR = tempfile.mkdtemp(prefix="fixtrace_test_uploads_")
os.environ["ENVIRONMENT"] = "test"
os.environ["DEMO_MODE"] = "true"
os.environ["ENABLE_YOLO"] = "false"
os.environ["UPLOAD_DIR"] = _TEST_UPLOAD_DIR

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.seed_demo import seed_demo_data


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    SessionTesting = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionTesting()
    seed_demo_data(db)
    db.close()
    yield engine


@pytest.fixture()
def db_session(test_engine):
    SessionTesting = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    db = SessionTesting()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
