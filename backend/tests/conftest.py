"""Isolated test fixtures for EduPredict backend API tests."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as app_main
from app.database.session import Base, get_db
from app.models import ModelVersion, Prediction  # noqa: F401


@pytest.fixture()
def isolated_db_session_factory(tmp_path: Path):
    """Create an isolated per-test SQLite database and session factory."""
    db_path = tmp_path / "test_edupredict.db"
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield TestingSessionLocal
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(isolated_db_session_factory, monkeypatch) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired strictly to the isolated test database."""

    def override_get_db() -> Generator[Session, None, None]:
        db = isolated_db_session_factory()
        try:
            yield db
        finally:
            db.close()

    # Ensure startup lifespan model_versions sync also uses the isolated test DB
    monkeypatch.setattr(app_main, "SessionLocal", isolated_db_session_factory)
    app_main.app.dependency_overrides[get_db] = override_get_db

    with TestClient(app_main.app) as test_client:
        yield test_client

    app_main.app.dependency_overrides.clear()


@pytest.fixture()
def valid_student_payload() -> dict[str, Any]:
    """Return a valid 30-feature student payload matching StudentFeaturesInput."""
    return {
        "age": 17,
        "Medu": 3,
        "Fedu": 2,
        "traveltime": 1,
        "studytime": 2,
        "failures": 0,
        "famrel": 4,
        "freetime": 3,
        "goout": 3,
        "Dalc": 1,
        "Walc": 2,
        "health": 4,
        "absences": 4,
        "school": "GP",
        "sex": "F",
        "address": "U",
        "famsize": "GT3",
        "Pstatus": "T",
        "Mjob": "services",
        "Fjob": "other",
        "reason": "course",
        "guardian": "mother",
        "schoolsup": "no",
        "famsup": "yes",
        "paid": "no",
        "activities": "yes",
        "nursery": "yes",
        "higher": "yes",
        "internet": "yes",
        "romantic": "no",
    }
