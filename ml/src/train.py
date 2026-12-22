"""Model training, cross-validation comparison, hyperparameter tuning, and serialization."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, KFold
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from ml.src.evaluate import (
    compute_regression_metrics,
    cross_validate_pipeline,
    generate_diagnostic_plots,
)
from ml.src.preprocessing import (
    CATEGORICAL_FEATURES,
    DEFAULT_RANDOM_STATE,
    EXCLUDED_GRADE_COLUMNS,
    FEATURE_COLUMNS,
    NUMERICAL_FEATURES,
    TARGET_COLUMN,
    build_preprocessor,
    export_feature_schema,
    load_raw_dataset,
    prepare_features_and_target,
    split_dataset,
)

logger = logging.getLogger(__name__)

ML_DIR = Path(__file__).resolve().parents[1]
ARTIFACTS_DIR = ML_DIR / "artifacts"
PIPELINE_ARTIFACT_PATH = ARTIFACTS_DIR / "student_performance_pipeline.pkl"
METADATA_ARTIFACT_PATH = ARTIFACTS_DIR / "model_metadata.json"
EVALUATION_PLOTS_DIR = ARTIFACTS_DIR / "evaluation_plots"

MODEL_VERSION = "1.0.0"


def get_candidate_models(random_state: int = DEFAULT_RANDOM_STATE) -> dict[str, Any]:
    """Return the five specified regression models for baseline and comparison."""
    return {
        "DummyRegressor": DummyRegressor(strategy="mean"),
        "LinearRegression": LinearRegression(),
        "DecisionTreeRegressor": DecisionTreeRegressor(random_state=random_state),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=100, random_state=random_state, n_jobs=1
        ),
        "GradientBoostingRegressor": GradientBoostingRegressor(random_state=random_state),
    }


def compare_models_cv(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> list[dict[str, Any]]:
    """Evaluate all 5 models via 5-fold CV strictly on training data."""
    results: list[dict[str, Any]] = []
    for name, estimator in get_candidate_models(random_state=random_state).items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("model", estimator),
            ]
        )
        cv_scores = cross_validate_pipeline(
            pipeline, X_train, y_train, n_splits=5, random_state=random_state
        )
        results.append({"algorithm": name, **cv_scores})
        logger.info(
            "CV %-26s | RMSE=%.4f (+/-%.4f) | MAE=%.4f | R2=%.4f",
            name,
            cv_scores["cv_rmse_mean"],
            cv_scores["cv_rmse_std"],
            cv_scores["cv_mae_mean"],
            cv_scores["cv_r2_mean"],
        )

    results.sort(key=lambda r: r["cv_rmse_mean"])
    return results


def tune_candidate_models(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> list[dict[str, Any]]:
    """Run memory-safe GridSearchCV on top non-baseline candidates using training data only."""
    cv = KFold(n_splits=5, shuffle=True, random_state=random_state)

    tuning_specs: list[tuple[str, Any, dict[str, list[Any]]]] = [
        (
            "RandomForestRegressor",
            RandomForestRegressor(random_state=random_state, n_jobs=1),
            {
                "model__n_estimators": [100, 200],
                "model__max_depth": [4, 6, 8, None],
                "model__min_samples_leaf": [2, 5, 10],
            },
        ),
        (
            "GradientBoostingRegressor",
            GradientBoostingRegressor(random_state=random_state),
            {
                "model__n_estimators": [50, 100, 150],
                "model__learning_rate": [0.03, 0.05, 0.1],
                "model__max_depth": [2, 3],
                "model__min_samples_leaf": [3, 5],
            },
        ),
        (
            "DecisionTreeRegressor",
            DecisionTreeRegressor(random_state=random_state),
            {
                "model__max_depth": [2, 3, 4, 5, 6],
                "model__min_samples_leaf": [5, 10, 15],
            },
        ),
    ]

    tuned_results: list[dict[str, Any]] = []
    for name, estimator, param_grid in tuning_specs:
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("model", estimator),
            ]
        )
        search = GridSearchCV(
            estimator=pipeline,
            param_grid=param_grid,
            cv=cv,
            scoring="neg_root_mean_squared_error",
            n_jobs=1,
            refit=True,
        )
        search.fit(X_train, y_train)
        best_cv_rmse = round(float(-search.best_score_), 4)
        best_cv_metrics = cross_validate_pipeline(
            search.best_estimator_, X_train, y_train, n_splits=5, random_state=random_state
        )
        clean_params = {k.replace("model__", ""): v for k, v in search.best_params_.items()}
        logger.info(
            "Tuned %-24s | Best CV RMSE=%.4f | CV R2=%.4f | Params=%s",
            name,
            best_cv_rmse,
            best_cv_metrics["cv_r2_mean"],
            clean_params,
        )
        tuned_results.append(
            {
                "algorithm": name,
                "best_params": clean_params,
                "cv_metrics": best_cv_metrics,
                "pipeline": search.best_estimator_,
            }
        )

    tuned_results.sort(key=lambda r: r["cv_metrics"]["cv_rmse_mean"])
    return tuned_results


def train_and_save() -> dict[str, Any]:
    """Execute full ML training workflow and save pipeline and metadata artifacts."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    export_feature_schema()

    df = load_raw_dataset()
    X, y = prepare_features_and_target(df)
    X_train, X_test, y_train, y_test = split_dataset(X, y)

    logger.info("Training split: %s | Test split: %s", X_train.shape, X_test.shape)

    # 1. Compare all 5 models via 5-fold CV on training data only
    cv_comparison = compare_models_cv(X_train, y_train)

    # 2. Tune top candidate models via GridSearchCV on training data only
    tuned_candidates = tune_candidate_models(X_train, y_train)
    best_candidate = tuned_candidates[0]
    final_pipeline: Pipeline = best_candidate["pipeline"]
    final_algorithm: str = best_candidate["algorithm"]

    # 3. Evaluate final selected model on train and untouched test set.
    # Compute both unconstrained raw predictions and [0, 20] bounded predictions
    # to verify consistency with the inference-time bounded-output contract.
    y_train_raw = np.asarray(final_pipeline.predict(X_train), dtype=float)
    y_test_raw = np.asarray(final_pipeline.predict(X_test), dtype=float)

    y_train_pred = np.clip(y_train_raw, 0.0, 20.0)
    y_test_pred = np.clip(y_test_raw, 0.0, 20.0)

    raw_train_metrics = compute_regression_metrics(y_train, y_train_raw)
    train_metrics = compute_regression_metrics(y_train, y_train_pred)
    raw_test_metrics = compute_regression_metrics(y_test, y_test_raw)
    test_metrics = compute_regression_metrics(y_test, y_test_pred)

    clipping_comparison = {
        "bounds": [0.0, 20.0],
        "rationale": (
            "G3 is defined on a 0-20 scale; clipping guarantees valid grade bounds "
            "for downstream API/UI consumers even on out-of-distribution inputs."
        ),
        "train_clipped_count": int(np.sum((y_train_raw < 0.0) | (y_train_raw > 20.0))),
        "test_clipped_count": int(np.sum((y_test_raw < 0.0) | (y_test_raw > 20.0))),
        "raw_train_range": [round(float(y_train_raw.min()), 4), round(float(y_train_raw.max()), 4)],
        "raw_test_range": [round(float(y_test_raw.min()), 4), round(float(y_test_raw.max()), 4)],
        "raw_train_metrics": raw_train_metrics,
        "clipped_train_metrics": train_metrics,
        "raw_test_metrics": raw_test_metrics,
        "clipped_test_metrics": test_metrics,
        "train_metrics_unchanged": raw_train_metrics == train_metrics,
        "test_metrics_unchanged": raw_test_metrics == test_metrics,
    }

    # Also compute DummyRegressor baseline on test set for reference comparison
    dummy_pipeline = Pipeline(
        steps=[("preprocessor", build_preprocessor()), ("model", DummyRegressor(strategy="mean"))]
    )
    dummy_pipeline.fit(X_train, y_train)
    dummy_test_metrics = compute_regression_metrics(y_test, dummy_pipeline.predict(X_test))

    # 4. Generate diagnostic plots on the test set
    residual_summary = generate_diagnostic_plots(
        y_test=y_test,
        y_pred=y_test_pred,
        output_dir=EVALUATION_PLOTS_DIR,
        model_label=final_algorithm,
    )

    # 5. Save complete fitted preprocessing + model pipeline
    joblib.dump(final_pipeline, PIPELINE_ARTIFACT_PATH)
    logger.info("Saved pipeline artifact to %s", PIPELINE_ARTIFACT_PATH)

    # 6. Save model metadata
    metadata: dict[str, Any] = {
        "model_name": "EduPredict Student Performance Regressor",
        "model_version": MODEL_VERSION,
        "algorithm": final_algorithm,
        "best_params": best_candidate["best_params"],
        "target": TARGET_COLUMN,
        "excluded_features": list(EXCLUDED_GRADE_COLUMNS),
        "features": FEATURE_COLUMNS,
        "numerical_features": NUMERICAL_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "dataset": {
            "source": "UCI Student Performance (student-mat.csv)",
            "total_rows": int(len(df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "random_state": DEFAULT_RANDOM_STATE,
        },
        "model_selection_cv_metrics": best_candidate["cv_metrics"],
        "cv_metrics": best_candidate["cv_metrics"],
        "train_metrics": train_metrics,
        "test_metrics": test_metrics,
        "prediction_range_strategy": clipping_comparison,
        "baseline_test_metrics": dummy_test_metrics,
        "cv_comparison": cv_comparison,
        "tuned_comparison": [
            {
                "algorithm": item["algorithm"],
                "best_params": item["best_params"],
                "model_selection_cv_metrics": item["cv_metrics"],
            }
            for item in tuned_candidates
        ],
        "residual_summary": residual_summary,
        "artifact_path": "ml/artifacts/student_performance_pipeline.pkl",
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    METADATA_ARTIFACT_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("Saved model metadata to %s", METADATA_ARTIFACT_PATH)

    return metadata


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    result = train_and_save()
    print("\n=== FINAL SELECTED MODEL SUMMARY ===")
    print(f"Algorithm: {result['algorithm']} (v{result['model_version']})")
    print(f"Best Params: {result['best_params']}")
    print(f"CV Metrics: {result['cv_metrics']}")
    print(f"Train Metrics: {result['train_metrics']}")
    print(f"Test Metrics: {result['test_metrics']}")
    print(f"Baseline Test Metrics: {result['baseline_test_metrics']}")
