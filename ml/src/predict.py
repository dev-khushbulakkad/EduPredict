"""Inference helpers for loading the serialized EduPredict pipeline and predicting G3."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.src.preprocessing import FEATURE_COLUMNS

ML_DIR = Path(__file__).resolve().parents[1]
DEFAULT_PIPELINE_PATH = ML_DIR / "artifacts" / "student_performance_pipeline.pkl"
DEFAULT_METADATA_PATH = ML_DIR / "artifacts" / "model_metadata.json"


def load_pipeline(pipeline_path: Path = DEFAULT_PIPELINE_PATH) -> Any:
    """Load the serialized Scikit-learn preprocessing + model pipeline."""
    if not pipeline_path.exists():
        raise FileNotFoundError(f"Model pipeline artifact not found at {pipeline_path}")
    return joblib.load(pipeline_path)


def load_model_metadata(metadata_path: Path = DEFAULT_METADATA_PATH) -> dict[str, Any]:
    """Load model metadata and evaluation metrics JSON."""
    if not metadata_path.exists():
        raise FileNotFoundError(f"Model metadata not found at {metadata_path}")
    return json.loads(metadata_path.read_text(encoding="utf-8"))


def predict_grade(
    student_features: dict[str, Any],
    pipeline: Any | None = None,
    clip: bool = True,
) -> float:
    """Predict a single student's final G3 score.

    By default (clip=True), applies the bounded-output inference contract [0.0, 20.0]
    matching the UCI Portuguese 0-20 grading scale and training-time evaluation.
    Pass clip=False to inspect the unconstrained raw estimator output.
    """
    missing = [col for col in FEATURE_COLUMNS if col not in student_features]
    if missing:
        raise ValueError(f"Missing required features for prediction: {missing}")

    active_pipeline = pipeline if pipeline is not None else load_pipeline()
    ordered_row = {col: student_features[col] for col in FEATURE_COLUMNS}
    input_df = pd.DataFrame([ordered_row], columns=FEATURE_COLUMNS)

    raw_pred = float(active_pipeline.predict(input_df)[0])
    final_pred = float(np.clip(raw_pred, 0.0, 20.0)) if clip else raw_pred
    return round(final_pred, 2)
