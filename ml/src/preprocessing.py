"""Modular data loading, feature schema, train-test splitting, and preprocessing pipeline."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

logger = logging.getLogger(__name__)

ML_DIR = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = ML_DIR / "data" / "raw" / "student-mat.csv"
FEATURE_SCHEMA_PATH = ML_DIR / "artifacts" / "feature_schema.json"

TARGET_COLUMN = "G3"
EXCLUDED_GRADE_COLUMNS = ("G1", "G2")
DEFAULT_TEST_SIZE = 0.2
DEFAULT_RANDOM_STATE = 42

NUMERICAL_FEATURES: list[str] = [
    "age",
    "Medu",
    "Fedu",
    "traveltime",
    "studytime",
    "failures",
    "famrel",
    "freetime",
    "goout",
    "Dalc",
    "Walc",
    "health",
    "absences",
]

CATEGORICAL_FEATURES: list[str] = [
    "school",
    "sex",
    "address",
    "famsize",
    "Pstatus",
    "Mjob",
    "Fjob",
    "reason",
    "guardian",
    "schoolsup",
    "famsup",
    "paid",
    "activities",
    "nursery",
    "higher",
    "internet",
    "romantic",
]

FEATURE_COLUMNS: list[str] = NUMERICAL_FEATURES + CATEGORICAL_FEATURES

FEATURE_METADATA: dict[str, dict[str, Any]] = {
    "age": {"type": "int", "min": 15, "max": 22, "description": "Student age (15–22)"},
    "Medu": {"type": "int", "min": 0, "max": 4, "description": "Mother's education (0=none, 4=higher)"},
    "Fedu": {"type": "int", "min": 0, "max": 4, "description": "Father's education (0=none, 4=higher)"},
    "traveltime": {"type": "int", "min": 1, "max": 4, "description": "Home to school travel time (1=<15m, 4=>1h)"},
    "studytime": {"type": "int", "min": 1, "max": 4, "description": "Weekly study time (1=<2h, 4=>10h)"},
    "failures": {"type": "int", "min": 0, "max": 4, "description": "Number of past class failures (0–4)"},
    "famrel": {"type": "int", "min": 1, "max": 5, "description": "Family relationship quality (1–5)"},
    "freetime": {"type": "int", "min": 1, "max": 5, "description": "Free time after school (1–5)"},
    "goout": {"type": "int", "min": 1, "max": 5, "description": "Going out with friends (1–5)"},
    "Dalc": {"type": "int", "min": 1, "max": 5, "description": "Workday alcohol consumption (1–5)"},
    "Walc": {"type": "int", "min": 1, "max": 5, "description": "Weekend alcohol consumption (1–5)"},
    "health": {"type": "int", "min": 1, "max": 5, "description": "Current health status (1–5)"},
    "absences": {"type": "int", "min": 0, "max": 93, "description": "Number of school absences (0–93)"},
    "school": {"type": "category", "options": ["GP", "MS"], "description": "Student's school"},
    "sex": {"type": "category", "options": ["F", "M"], "description": "Student's gender code"},
    "address": {"type": "category", "options": ["U", "R"], "description": "Home address type (Urban/Rural)"},
    "famsize": {"type": "category", "options": ["LE3", "GT3"], "description": "Family size (<=3 or >3)"},
    "Pstatus": {"type": "category", "options": ["T", "A"], "description": "Parent cohabitation status (Together/Apart)"},
    "Mjob": {"type": "category", "options": ["at_home", "health", "other", "services", "teacher"], "description": "Mother's job"},
    "Fjob": {"type": "category", "options": ["at_home", "health", "other", "services", "teacher"], "description": "Father's job"},
    "reason": {"type": "category", "options": ["course", "home", "reputation", "other"], "description": "Reason to choose school"},
    "guardian": {"type": "category", "options": ["mother", "father", "other"], "description": "Student's guardian"},
    "schoolsup": {"type": "category", "options": ["yes", "no"], "description": "Extra educational support"},
    "famsup": {"type": "category", "options": ["yes", "no"], "description": "Family educational support"},
    "paid": {"type": "category", "options": ["yes", "no"], "description": "Extra paid Math classes"},
    "activities": {"type": "category", "options": ["yes", "no"], "description": "Extra-curricular activities"},
    "nursery": {"type": "category", "options": ["yes", "no"], "description": "Attended nursery school"},
    "higher": {"type": "category", "options": ["yes", "no"], "description": "Wants higher education"},
    "internet": {"type": "category", "options": ["yes", "no"], "description": "Home internet access"},
    "romantic": {"type": "category", "options": ["yes", "no"], "description": "In a romantic relationship"},
}


def load_raw_dataset(data_path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Load the raw UCI Mathematics dataset read-only without modifying it."""
    if not data_path.exists():
        raise FileNotFoundError(f"Raw dataset not found at {data_path}")
    df = pd.read_csv(data_path, sep=";")
    logger.info("Loaded raw dataset from %s with shape %s", data_path, df.shape)
    return df


def prepare_features_and_target(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Separate input features and target G3, strictly excluding G1 and G2."""
    missing_cols = [c for c in FEATURE_COLUMNS + [TARGET_COLUMN] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing expected columns: {missing_cols}")

    # Drop G1 and G2 explicitly and retain all G3 == 0 records as valid outcomes
    X = df[FEATURE_COLUMNS].copy()
    y = df[TARGET_COLUMN].astype(float).copy()
    return X, y


def split_dataset(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = DEFAULT_TEST_SIZE,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Perform a reproducible train-test split before any preprocessing is fitted."""
    return train_test_split(X, y, test_size=test_size, random_state=random_state)


def build_preprocessor(
    numerical_features: list[str] = NUMERICAL_FEATURES,
    categorical_features: list[str] = CATEGORICAL_FEATURES,
) -> ColumnTransformer:
    """Build a reproducible Scikit-learn ColumnTransformer for numerical and categorical features."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numerical_features),
            ("cat", categorical_transformer, categorical_features),
        ],
        remainder="drop",
    )
    return preprocessor


def export_feature_schema(output_path: Path = FEATURE_SCHEMA_PATH) -> dict[str, Any]:
    """Save the finalized feature schema to JSON for consistent ML, backend, and frontend use."""
    schema = {
        "target": TARGET_COLUMN,
        "excluded_features": list(EXCLUDED_GRADE_COLUMNS),
        "numerical_features": NUMERICAL_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "all_features": FEATURE_COLUMNS,
        "feature_count": len(FEATURE_COLUMNS),
        "features": FEATURE_METADATA,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    logger.info("Exported feature schema to %s", output_path)
    return schema


def get_transformed_feature_names(preprocessor: ColumnTransformer) -> list[str]:
    """Extract output feature names from a fitted ColumnTransformer."""
    if hasattr(preprocessor, "get_feature_names_out"):
        return preprocessor.get_feature_names_out().tolist()
    return []


def run_preprocessing_verification() -> dict[str, Any]:
    """Run an end-to-end preprocessing check and export feature_schema.json."""
    df = load_raw_dataset()
    X, y = prepare_features_and_target(df)
    X_train, X_test, y_train, y_test = split_dataset(X, y)

    preprocessor = build_preprocessor()
    X_train_transformed = preprocessor.fit_transform(X_train)
    X_test_transformed = preprocessor.transform(X_test)
    schema = export_feature_schema()

    return {
        "raw_shape": df.shape,
        "feature_count": X.shape[1],
        "train_shape": X_train.shape,
        "test_shape": X_test.shape,
        "transformed_train_shape": X_train_transformed.shape,
        "transformed_test_shape": X_test_transformed.shape,
        "train_nan_count": int(np.isnan(X_train_transformed).sum()),
        "test_nan_count": int(np.isnan(X_test_transformed).sum()),
        "schema_path": str(FEATURE_SCHEMA_PATH),
        "schema_feature_count": schema["feature_count"],
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    summary = run_preprocessing_verification()
    print(json.dumps(summary, indent=2))
