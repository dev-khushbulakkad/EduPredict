"""Database CRUD services for predictions and model versions."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.model_version import ModelVersion
from app.models.prediction import Prediction


def create_prediction(
    db: Session,
    student_features: dict[str, Any],
    predicted_score: float,
    model_version: str,
) -> Prediction:
    """Persist a new prediction record to the database."""
    record = Prediction(
        student_features=student_features,
        predicted_score=Decimal(f"{predicted_score:.2f}"),
        model_version=model_version,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_predictions(
    db: Session,
    limit: int = 50,
    offset: int = 0,
    sort_order: str = "desc",
) -> tuple[list[Prediction], int]:
    """Return paginated predictions and total record count."""
    total = db.scalar(select(func.count()).select_from(Prediction)) or 0
    order_col = desc(Prediction.created_at) if sort_order == "desc" else Prediction.created_at
    stmt = select(Prediction).order_by(order_col).offset(offset).limit(limit)
    items = list(db.scalars(stmt).all())
    return items, int(total)


def get_prediction_by_id(db: Session, prediction_id: uuid.UUID) -> Prediction | None:
    """Retrieve a single prediction record by UUID."""
    return db.get(Prediction, prediction_id)


def delete_prediction_by_id(db: Session, prediction_id: uuid.UUID) -> bool:
    """Delete a prediction record by UUID; returns True if deleted."""
    record = db.get(Prediction, prediction_id)
    if record is None:
        return False
    db.delete(record)
    db.commit()
    return True


def sync_model_version(db: Session, metadata: dict[str, Any]) -> ModelVersion:
    """Insert model version metadata if not already recorded in model_versions."""
    version_str = str(metadata["model_version"])
    existing = db.scalar(
        select(ModelVersion).where(ModelVersion.model_version == version_str)
    )
    if existing is not None:
        return existing

    record = ModelVersion(
        model_name=str(metadata["model_name"]),
        model_version=version_str,
        algorithm=str(metadata["algorithm"]),
        evaluation_metrics={
            "model_selection_cv_metrics": metadata.get("model_selection_cv_metrics", {}),
            "test_metrics": metadata.get("test_metrics", {}),
            "baseline_test_metrics": metadata.get("baseline_test_metrics", {}),
        },
        artifact_reference=str(metadata.get("artifact_path", "student_performance_pipeline.pkl")),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
