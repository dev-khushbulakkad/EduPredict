"""Automated tests for serialized ML pipeline loading, reproducibility, range, and schema consistency."""

import json

import numpy as np
import pytest

from ml.src.predict import (
    DEFAULT_METADATA_PATH,
    DEFAULT_PIPELINE_PATH,
    load_model_metadata,
    load_pipeline,
    predict_grade,
)
from ml.src.preprocessing import (
    EXCLUDED_GRADE_COLUMNS,
    FEATURE_COLUMNS,
    FEATURE_SCHEMA_PATH,
    load_raw_dataset,
    prepare_features_and_target,
    split_dataset,
)


def _sample_student_dict() -> dict:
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


def test_model_and_metadata_artifacts_load():
    assert DEFAULT_PIPELINE_PATH.exists()
    assert DEFAULT_METADATA_PATH.exists()

    pipeline = load_pipeline()
    metadata = load_model_metadata()

    assert hasattr(pipeline, "predict")
    assert "preprocessor" in pipeline.named_steps
    assert "model" in pipeline.named_steps
    assert metadata["model_version"] == "1.0.0"
    assert metadata["algorithm"] in {
        "GradientBoostingRegressor",
        "RandomForestRegressor",
        "DecisionTreeRegressor",
        "LinearRegression",
    }
    # Verify metadata paths are project-relative (portable across environments)
    assert not metadata["artifact_path"].startswith("/")
    assert not metadata["residual_summary"]["plot_path"].startswith("/")


def test_inference_reproducibility():
    pipeline = load_pipeline()
    sample = _sample_student_dict()

    pred_1 = predict_grade(sample, pipeline=pipeline)
    pred_2 = predict_grade(sample, pipeline=pipeline)

    assert isinstance(pred_1, float)
    assert pred_1 == pred_2


def test_bounded_inference_contract_and_raw_distinction():
    """Verify the [0, 20] bounded inference contract while distinguishing raw estimator output.

    Note: This test validates that predict_grade(..., clip=True) enforces the [0, 20]
    grade contract, not that unconstrained raw model predictions are guaranteed to stay
    inside [0, 20] for all possible out-of-distribution inputs.
    """
    pipeline = load_pipeline()
    df = load_raw_dataset()
    X, y = prepare_features_and_target(df)
    _, X_test, _, _ = split_dataset(X, y)

    for _, row in X_test.iterrows():
        row_dict = row.to_dict()
        raw_pred = predict_grade(row_dict, pipeline=pipeline, clip=False)
        bounded_pred = predict_grade(row_dict, pipeline=pipeline, clip=True)

        assert np.isfinite(raw_pred)
        assert 0.0 <= bounded_pred <= 20.0
        assert bounded_pred == round(float(np.clip(raw_pred, 0.0, 20.0)), 2)

    # Extreme / unseen category edge case
    extreme = _sample_student_dict()
    extreme["failures"] = 4
    extreme["absences"] = 93
    extreme["Mjob"] = "unknown_occupation"
    raw_extreme = predict_grade(extreme, pipeline=pipeline, clip=False)
    bounded_extreme = predict_grade(extreme, pipeline=pipeline, clip=True)

    assert np.isfinite(raw_extreme)
    assert 0.0 <= bounded_extreme <= 20.0
    assert bounded_extreme == round(float(np.clip(raw_extreme, 0.0, 20.0)), 2)


def test_inference_schema_consistency():
    feature_schema = json.loads(FEATURE_SCHEMA_PATH.read_text(encoding="utf-8"))
    metadata = load_model_metadata()

    assert metadata["features"] == FEATURE_COLUMNS
    assert feature_schema["all_features"] == FEATURE_COLUMNS
    assert metadata["excluded_features"] == list(EXCLUDED_GRADE_COLUMNS)
    assert "G1" not in metadata["features"]
    assert "G2" not in metadata["features"]

    # Missing required feature must raise ValueError
    incomplete = _sample_student_dict()
    incomplete.pop("studytime")
    with pytest.raises(ValueError, match="Missing required features"):
        predict_grade(incomplete)
