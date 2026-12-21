"""Unit tests for ml/src/preprocessing.py."""

import json
import numpy as np
import pandas as pd
import pytest

from ml.src.preprocessing import (
    CATEGORICAL_FEATURES,
    EXCLUDED_GRADE_COLUMNS,
    FEATURE_COLUMNS,
    FEATURE_METADATA,
    FEATURE_SCHEMA_PATH,
    NUMERICAL_FEATURES,
    TARGET_COLUMN,
    build_preprocessor,
    export_feature_schema,
    load_raw_dataset,
    prepare_features_and_target,
    split_dataset,
)


def test_load_raw_dataset_shape_and_g3_zero_retained():
    df = load_raw_dataset()
    assert df.shape == (395, 33)
    assert int((df[TARGET_COLUMN] == 0).sum()) == 38


def test_prepare_features_excludes_g1_g2_and_target():
    df = load_raw_dataset()
    X, y = prepare_features_and_target(df)

    for col in EXCLUDED_GRADE_COLUMNS + (TARGET_COLUMN,):
        assert col not in X.columns

    assert list(X.columns) == FEATURE_COLUMNS
    assert len(X) == 395
    assert len(y) == 395


def test_split_is_reproducible_and_correct_size():
    df = load_raw_dataset()
    X, y = prepare_features_and_target(df)

    X_tr1, X_te1, y_tr1, y_te1 = split_dataset(X, y)
    X_tr2, X_te2, y_tr2, y_te2 = split_dataset(X, y)

    assert X_tr1.shape == (316, 30)
    assert X_te1.shape == (79, 30)
    pd.testing.assert_frame_equal(X_tr1, X_tr2)
    pd.testing.assert_frame_equal(X_te1, X_te2)
    pd.testing.assert_series_equal(y_tr1, y_tr2)
    pd.testing.assert_series_equal(y_te1, y_te2)


def test_preprocessor_no_leakage_and_handles_unknown_categories():
    df = load_raw_dataset()
    X, y = prepare_features_and_target(df)
    X_train, X_test, _, _ = split_dataset(X, y)

    preprocessor = build_preprocessor()
    X_train_t = preprocessor.fit_transform(X_train)
    X_test_t = preprocessor.transform(X_test)

    assert X_train_t.shape[0] == 316
    assert X_test_t.shape[0] == 79
    assert X_train_t.shape[1] == X_test_t.shape[1]
    assert int(np.isnan(X_train_t).sum()) == 0
    assert int(np.isnan(X_test_t).sum()) == 0

    # Verify StandardScaler learned mean_ and scale_ strictly from X_train, not full X
    fitted_scaler = preprocessor.named_transformers_["num"].named_steps["scaler"]
    train_num = X_train[NUMERICAL_FEATURES].to_numpy(dtype=float)
    full_num = X[NUMERICAL_FEATURES].to_numpy(dtype=float)
    np.testing.assert_allclose(fitted_scaler.mean_, train_num.mean(axis=0))
    np.testing.assert_allclose(fitted_scaler.scale_, train_num.std(axis=0, ddof=0))
    assert not np.allclose(fitted_scaler.mean_, full_num.mean(axis=0))
    assert not np.allclose(fitted_scaler.scale_, full_num.std(axis=0, ddof=0))

    # Simulate unseen category and missing value at inference time
    X_unseen = X_test.iloc[[0]].copy()
    X_unseen.loc[X_unseen.index[0], "Mjob"] = "unseen_job_category"
    X_unseen.loc[X_unseen.index[0], "absences"] = np.nan
    X_unseen_t = preprocessor.transform(X_unseen)

    assert X_unseen_t.shape == (1, X_train_t.shape[1])
    assert int(np.isnan(X_unseen_t).sum()) == 0


def test_feature_schema_consistency_and_export(tmp_path):
    assert set(FEATURE_METADATA.keys()) == set(FEATURE_COLUMNS)
    assert len(NUMERICAL_FEATURES) == 13
    assert len(CATEGORICAL_FEATURES) == 17

    out_path = tmp_path / "feature_schema.json"
    schema = export_feature_schema(out_path)
    loaded = json.loads(out_path.read_text(encoding="utf-8"))

    assert loaded == schema
    assert loaded["excluded_features"] == ["G1", "G2"]
    assert loaded["feature_count"] == 30
    assert FEATURE_SCHEMA_PATH.name == "feature_schema.json"
