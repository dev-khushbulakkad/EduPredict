"""Evaluation metrics, cross-validation scoring, and diagnostic plotting utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate


def compute_regression_metrics(y_true: np.ndarray | pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, MSE, RMSE, and R2 for regression predictions."""
    mae = float(mean_absolute_error(y_true, y_pred))
    mse = float(mean_squared_error(y_true, y_pred))
    rmse = float(np.sqrt(mse))
    r2 = float(r2_score(y_true, y_pred))
    return {
        "mae": round(mae, 4),
        "mse": round(mse, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
    }


def cross_validate_pipeline(
    pipeline: BaseEstimator,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    n_splits: int = 5,
    random_state: int = 42,
) -> dict[str, float]:
    """Run K-fold cross-validation strictly on training data using the full pipeline."""
    cv = KFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    scoring = {
        "mae": "neg_mean_absolute_error",
        "mse": "neg_mean_squared_error",
        "rmse": "neg_root_mean_squared_error",
        "r2": "r2",
    }
    scores = cross_validate(pipeline, X_train, y_train, cv=cv, scoring=scoring, n_jobs=1)

    return {
        "cv_mae_mean": round(float(-scores["test_mae"].mean()), 4),
        "cv_mae_std": round(float(scores["test_mae"].std()), 4),
        "cv_mse_mean": round(float(-scores["test_mse"].mean()), 4),
        "cv_rmse_mean": round(float(-scores["test_rmse"].mean()), 4),
        "cv_rmse_std": round(float(scores["test_rmse"].std()), 4),
        "cv_r2_mean": round(float(scores["test_r2"].mean()), 4),
        "cv_r2_std": round(float(scores["test_r2"].std()), 4),
    }


def generate_diagnostic_plots(
    y_test: pd.Series | np.ndarray,
    y_pred: np.ndarray,
    output_dir: Path,
    model_label: str,
) -> dict[str, Any]:
    """Generate actual-vs-predicted and residual analysis plots on the test set."""
    output_dir.mkdir(parents=True, exist_ok=True)
    y_true_arr = np.asarray(y_test, dtype=float)
    residuals = y_true_arr - y_pred

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    # Plot 1: Actual vs Predicted
    axes[0].scatter(y_true_arr, y_pred, alpha=0.7, color="#2563eb", edgecolors="white", linewidth=0.5)
    axes[0].plot([0, 20], [0, 20], linestyle="--", color="#dc2626", linewidth=1.5, label="Ideal (y = x)")
    axes[0].set_xlim(-0.5, 20.5)
    axes[0].set_ylim(-0.5, 20.5)
    axes[0].set_xlabel("Actual G3")
    axes[0].set_ylabel("Predicted G3")
    axes[0].set_title(f"Actual vs Predicted G3 ({model_label})", fontweight="bold")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # Plot 2: Residuals vs Predicted
    axes[1].scatter(y_pred, residuals, alpha=0.7, color="#0f766e", edgecolors="white", linewidth=0.5)
    axes[1].axhline(0.0, linestyle="--", color="#dc2626", linewidth=1.5)
    axes[1].set_xlabel("Predicted G3")
    axes[1].set_ylabel("Residual (Actual - Predicted)")
    axes[1].set_title(f"Residuals vs Predicted ({model_label})", fontweight="bold")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plot_path = output_dir / "actual_vs_predicted_and_residuals.png"
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)

    project_root = Path(__file__).resolve().parents[2]
    try:
        portable_plot_path = plot_path.resolve().relative_to(project_root).as_posix()
    except ValueError:
        portable_plot_path = plot_path.as_posix()

    return {
        "plot_path": portable_plot_path,
        "residual_mean": round(float(residuals.mean()), 4),
        "residual_std": round(float(residuals.std()), 4),
        "residual_min": round(float(residuals.min()), 4),
        "residual_max": round(float(residuals.max()), 4),
    }
