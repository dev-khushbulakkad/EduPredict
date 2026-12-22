"""FastAPI route definitions for EduPredict."""

from __future__ import annotations

import logging
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.prediction import (
    DeletePredictionResponse,
    HealthResponse,
    ModelInfoResponse,
    PredictionListResponse,
    PredictionRecord,
    StudentFeaturesInput,
)
from app.services.ml_service import MLService
from app.services.prediction_service import (
    create_prediction,
    delete_prediction_by_id,
    get_prediction_by_id,
    list_predictions,
)

logger = logging.getLogger(__name__)
router = APIRouter()


def get_ml_service(request: Request) -> MLService:
    """Dependency to retrieve the loaded MLService from app state."""
    ml_service: MLService | None = getattr(request.app.state, "ml_service", None)
    if ml_service is None or not ml_service.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML model is not loaded.",
        )
    return ml_service


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(request: Request, db: Session = Depends(get_db)) -> HealthResponse:
    """Check API server, ML model, and database connectivity."""
    ml_service: MLService | None = getattr(request.app.state, "ml_service", None)
    model_loaded = bool(ml_service and ml_service.is_loaded)
    model_version = ml_service.metadata.get("model_version") if model_loaded and ml_service and ml_service.metadata else None

    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception as exc:
        logger.warning("Database health check failed: %s", exc)

    overall_status = "healthy" if (model_loaded and db_connected) else "degraded"
    return HealthResponse(
        status=overall_status,
        model_loaded=model_loaded,
        database_connected=db_connected,
        model_version=model_version,
    )


@router.get("/model/info", response_model=ModelInfoResponse, tags=["Model"])
def get_model_info(ml_service: MLService = Depends(get_ml_service)) -> ModelInfoResponse:
    """Return active ML model metadata, feature schema, and evaluation metrics."""
    meta = ml_service.get_metadata()
    return ModelInfoResponse(
        model_name=meta["model_name"],
        model_version=meta["model_version"],
        algorithm=meta["algorithm"],
        best_params=meta["best_params"],
        target=meta["target"],
        excluded_features=meta["excluded_features"],
        features=meta["features"],
        numerical_features=meta["numerical_features"],
        categorical_features=meta["categorical_features"],
        dataset=meta["dataset"],
        model_selection_cv_metrics=meta.get("model_selection_cv_metrics", meta.get("cv_metrics", {})),
        test_metrics=meta["test_metrics"],
        baseline_test_metrics=meta["baseline_test_metrics"],
        prediction_range_strategy=meta.get("prediction_range_strategy", {}),
        limitations_note=(
            "G1 and G2 are excluded from the primary model. Predictions are statistical "
            "estimates on a 0-20 scale and not guaranteed academic outcomes."
        ),
    )


@router.post(
    "/predict",
    response_model=PredictionRecord,
    status_code=status.HTTP_201_CREATED,
    tags=["Predictions"],
)
def predict_student_performance(
    payload: StudentFeaturesInput,
    db: Session = Depends(get_db),
    ml_service: MLService = Depends(get_ml_service),
) -> PredictionRecord:
    """Generate a predicted final grade (G3) and store the record in PostgreSQL."""
    features_dict = payload.model_dump()
    predicted_score, model_version = ml_service.predict(features_dict)
    record = create_prediction(
        db=db,
        student_features=features_dict,
        predicted_score=predicted_score,
        model_version=model_version,
    )
    logger.info("Created prediction %s | score=%.2f | v%s", record.id, predicted_score, model_version)
    return PredictionRecord.model_validate(record)


@router.get("/predictions", response_model=PredictionListResponse, tags=["Predictions"])
def get_predictions(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    db: Session = Depends(get_db),
) -> PredictionListResponse:
    """Retrieve stored prediction history with pagination."""
    items, total = list_predictions(db=db, limit=limit, offset=offset, sort_order=sort_order)
    return PredictionListResponse(
        items=[PredictionRecord.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/predictions/{prediction_id}", response_model=PredictionRecord, tags=["Predictions"])
def get_prediction(
    prediction_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> PredictionRecord:
    """Retrieve a single prediction record by ID."""
    record = get_prediction_by_id(db=db, prediction_id=prediction_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Prediction {prediction_id} not found.",
        )
    return PredictionRecord.model_validate(record)


@router.delete(
    "/predictions/{prediction_id}",
    response_model=DeletePredictionResponse,
    tags=["Predictions"],
)
def delete_prediction(
    prediction_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DeletePredictionResponse:
    """Delete a prediction record by ID."""
    deleted = delete_prediction_by_id(db=db, prediction_id=prediction_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Prediction {prediction_id} not found.",
        )
    logger.info("Deleted prediction %s", prediction_id)
    return DeletePredictionResponse(deleted=True, id=prediction_id)
