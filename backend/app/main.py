"""FastAPI application entry point for EduPredict."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.services.ml_service import MLService
from app.services.prediction_service import sync_model_version

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("edupredict.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load ML artifacts on startup and optionally sync model version metadata."""
    ml_service = MLService(
        artifact_path=settings.model_artifact_path,
        metadata_path=settings.model_metadata_path,
    )
    ml_service.load()
    app.state.ml_service = ml_service

    # Sync model version metadata if database tables already exist
    try:
        with SessionLocal() as db:
            sync_model_version(db, ml_service.get_metadata())
    except Exception as exc:
        logger.warning("Skipping model_versions sync on startup (run migrations if needed): %s", exc)

    yield


app = FastAPI(
    title="EduPredict API",
    description="Student Performance Intelligence & Prediction System REST API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unhandled exceptions without leaking internal tracebacks."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error."},
    )


app.include_router(router)
