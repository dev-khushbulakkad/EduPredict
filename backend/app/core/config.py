"""Application settings loaded safely from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent

# Load local backend/.env if present (never committed to git)
load_dotenv(BACKEND_DIR / ".env")


def _normalize_database_url(raw_url: str) -> str:
    """Ensure PostgreSQL URLs use the psycopg v3 SQLAlchemy dialect."""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://") and "+psycopg" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


def _resolve_repo_path(raw_path: str) -> Path:
    """Resolve relative paths against the repository root or backend directory."""
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    root_candidate = (PROJECT_ROOT / candidate).resolve()
    if root_candidate.exists():
        return root_candidate
    return (BACKEND_DIR / candidate).resolve()


class Settings:
    """Runtime settings for EduPredict API."""

    def __init__(self) -> None:
        self.environment: str = os.getenv("ENVIRONMENT", "development")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

        default_db = f"sqlite:///{(BACKEND_DIR / 'edupredict_dev.db').as_posix()}"
        self.database_url: str = _normalize_database_url(
            os.getenv("DATABASE_URL", default_db)
        )

        raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        self.cors_origins: list[str] = [
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        ]

        raw_model_path = os.getenv(
            "MODEL_ARTIFACT_PATH", "ml/artifacts/student_performance_pipeline.pkl"
        )
        raw_meta_path = os.getenv(
            "MODEL_METADATA_PATH", "ml/artifacts/model_metadata.json"
        )
        self.model_artifact_path: Path = _resolve_repo_path(raw_model_path)
        self.model_metadata_path: Path = _resolve_repo_path(raw_meta_path)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
