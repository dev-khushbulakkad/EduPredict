"""ML pipeline loading and inference service."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class MLService:
    """Loads the serialized Scikit-learn pipeline and metadata once for inference."""

    def __init__(self, artifact_path: Path, metadata_path: Path) -> None:
        self.artifact_path = artifact_path
        self.metadata_path = metadata_path
        self.pipeline: Any | None = None
        self.metadata: dict[str, Any] | None = None

    @property
    def is_loaded(self) -> bool:
        return self.pipeline is not None and self.metadata is not None

    def load(self) -> None:
        """Load pipeline and metadata from disk."""
        if not self.artifact_path.exists():
            raise FileNotFoundError(f"Model artifact not found at {self.artifact_path}")
        if not self.metadata_path.exists():
            raise FileNotFoundError(f"Model metadata not found at {self.metadata_path}")

        self.pipeline = joblib.load(self.artifact_path)
        self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        logger.info(
            "Loaded ML model '%s' v%s (%s)",
            self.metadata.get("model_name"),
            self.metadata.get("model_version"),
            self.metadata.get("algorithm"),
        )

    def get_metadata(self) -> dict[str, Any]:
        """Return loaded model metadata."""
        if not self.is_loaded or self.metadata is None:
            raise RuntimeError("ML model metadata is not loaded.")
        return self.metadata

    def predict(self, student_features: dict[str, Any]) -> tuple[float, str]:
        """Run inference using the exact training feature order and [0, 20] bounded output."""
        if not self.is_loaded or self.pipeline is None or self.metadata is None:
            raise RuntimeError("ML pipeline is not loaded.")

        feature_columns: list[str] = self.metadata["features"]
        missing = [col for col in feature_columns if col not in student_features]
        if missing:
            raise ValueError(f"Missing required features: {missing}")

        ordered_row = {col: student_features[col] for col in feature_columns}
        input_df = pd.DataFrame([ordered_row], columns=feature_columns)

        raw_pred = float(self.pipeline.predict(input_df)[0])
        bounded_pred = round(float(np.clip(raw_pred, 0.0, 20.0)), 2)
        model_version = str(self.metadata["model_version"])
        return bounded_pred, model_version
