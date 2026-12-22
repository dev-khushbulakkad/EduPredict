"""ORM models package."""

from app.models.model_version import ModelVersion
from app.models.prediction import Prediction

__all__ = ["Prediction", "ModelVersion"]
