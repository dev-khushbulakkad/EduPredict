"""Pydantic schemas for EduPredict API requests and responses."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class StudentFeaturesInput(BaseModel):
    """Validated 30-feature student profile matching ml/artifacts/feature_schema.json."""

    model_config = ConfigDict(extra="forbid")

    # Numerical / ordinal features
    age: int = Field(..., ge=15, le=22, description="Student age (15-22)")
    Medu: int = Field(..., ge=0, le=4, description="Mother's education (0=none, 4=higher)")
    Fedu: int = Field(..., ge=0, le=4, description="Father's education (0=none, 4=higher)")
    traveltime: int = Field(..., ge=1, le=4, description="Home to school travel time (1-4)")
    studytime: int = Field(..., ge=1, le=4, description="Weekly study time category (1-4)")
    failures: int = Field(..., ge=0, le=4, description="Number of past class failures (0-4)")
    famrel: int = Field(..., ge=1, le=5, description="Family relationship quality (1-5)")
    freetime: int = Field(..., ge=1, le=5, description="Free time after school (1-5)")
    goout: int = Field(..., ge=1, le=5, description="Going out with friends (1-5)")
    Dalc: int = Field(..., ge=1, le=5, description="Workday alcohol consumption (1-5)")
    Walc: int = Field(..., ge=1, le=5, description="Weekend alcohol consumption (1-5)")
    health: int = Field(..., ge=1, le=5, description="Current health status (1-5)")
    absences: int = Field(..., ge=0, le=93, description="Number of school absences (0-93)")

    # Categorical / binary features
    school: Literal["GP", "MS"]
    sex: Literal["F", "M"]
    address: Literal["U", "R"]
    famsize: Literal["LE3", "GT3"]
    Pstatus: Literal["T", "A"]
    Mjob: Literal["at_home", "health", "other", "services", "teacher"]
    Fjob: Literal["at_home", "health", "other", "services", "teacher"]
    reason: Literal["course", "home", "reputation", "other"]
    guardian: Literal["mother", "father", "other"]
    schoolsup: Literal["yes", "no"]
    famsup: Literal["yes", "no"]
    paid: Literal["yes", "no"]
    activities: Literal["yes", "no"]
    nursery: Literal["yes", "no"]
    higher: Literal["yes", "no"]
    internet: Literal["yes", "no"]
    romantic: Literal["yes", "no"]


class PredictionRecord(BaseModel):
    """Serialized prediction record returned by API endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_features: dict[str, Any]
    predicted_score: float
    model_version: str
    created_at: datetime


class PredictionListResponse(BaseModel):
    """Paginated prediction history response."""

    items: list[PredictionRecord]
    total: int
    limit: int
    offset: int


class DeletePredictionResponse(BaseModel):
    """Confirmation payload after deleting a prediction."""

    deleted: bool
    id: uuid.UUID


class HealthResponse(BaseModel):
    """Health check response payload."""

    status: str
    model_loaded: bool
    database_connected: bool
    model_version: str | None = None


class ModelInfoResponse(BaseModel):
    """Model metadata and evaluation metrics response."""

    model_name: str
    model_version: str
    algorithm: str
    best_params: dict[str, Any]
    target: str
    excluded_features: list[str]
    features: list[str]
    numerical_features: list[str]
    categorical_features: list[str]
    dataset: dict[str, Any]
    model_selection_cv_metrics: dict[str, Any]
    test_metrics: dict[str, Any]
    baseline_test_metrics: dict[str, Any]
    prediction_range_strategy: dict[str, Any]
    limitations_note: str
