import { useCallback, useEffect, useState } from "react";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import StatCard from "../components/StatCard";
import { extractApiError, getModelInfo } from "../services/api";

export default function AboutModelPage() {
  const [info, setInfo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadModelInfo = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getModelInfo();
      setInfo(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModelInfo();
  }, [loadModelInfo]);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">About the ML Model</h1>
        <p className="page-subtitle">
          Live model metadata, evaluation metrics, and scope limitations from the
          FastAPI backend.
        </p>
      </div>

      {loading && <LoadingSpinner message="Fetching model metadata..." />}
      {!loading && error && <ErrorAlert message={error} onRetry={loadModelInfo} />}

      {!loading && !error && info && (
        <>
          <div className="stats-grid">
            <StatCard
              label="Selected Algorithm"
              value={info.algorithm}
              helper={`Version v${info.model_version}`}
            />
            <StatCard
              label="Test RMSE"
              value={info.test_metrics?.rmse ?? "—"}
              helper={`Baseline RMSE: ${info.baseline_test_metrics?.rmse ?? "—"}`}
            />
            <StatCard
              label="Test MAE"
              value={info.test_metrics?.mae ?? "—"}
              helper={`Baseline MAE: ${info.baseline_test_metrics?.mae ?? "—"}`}
            />
            <StatCard
              label="Test R² Score"
              value={info.test_metrics?.r2 ?? "—"}
              helper={`Test MSE: ${info.test_metrics?.mse ?? "—"}`}
            />
          </div>

          <div className="grid-2" style={{ marginBottom: "1.25rem" }}>
            <section className="card">
              <h2 className="section-title">Dataset &amp; Feature Scope</h2>
              <div className="kv-grid">
                <div className="kv-item">
                  <div className="kv-key">Dataset Source</div>
                  <div className="kv-val">{info.dataset?.source}</div>
                </div>
                <div className="kv-item">
                  <div className="kv-key">Total / Train / Test Rows</div>
                  <div className="kv-val">
                    {info.dataset?.total_rows} / {info.dataset?.train_rows} /{" "}
                    {info.dataset?.test_rows}
                  </div>
                </div>
                <div className="kv-item">
                  <div className="kv-key">Target Variable</div>
                  <div className="kv-val">{info.target} (0–20 scale)</div>
                </div>
                <div className="kv-item">
                  <div className="kv-key">Excluded Features</div>
                  <div className="kv-val">
                    {(info.excluded_features || []).join(", ")}
                  </div>
                </div>
              </div>
            </section>

            <section className="card">
              <h2 className="section-title">Model-Selection CV &amp; Hyperparameters</h2>
              <p className="section-desc">
                5-fold CV on training set only (used for model selection).
              </p>
              <div className="kv-grid">
                <div className="kv-item">
                  <div className="kv-key">CV RMSE (mean)</div>
                  <div className="kv-val">
                    {info.model_selection_cv_metrics?.cv_rmse_mean ?? "—"}
                  </div>
                </div>
                <div className="kv-item">
                  <div className="kv-key">CV R² (mean)</div>
                  <div className="kv-val">
                    {info.model_selection_cv_metrics?.cv_r2_mean ?? "—"}
                  </div>
                </div>
                {Object.entries(info.best_params || {}).map(([k, v]) => (
                  <div key={k} className="kv-item">
                    <div className="kv-key">{k}</div>
                    <div className="kv-val">{String(v)}</div>
                  </div>
                ))}
              </div>
            </section>
          </div>

          <section className="card">
            <h2 className="section-title">Important Limitations &amp; Responsible Use</h2>
            <p style={{ margin: "0 0 0.75rem", color: "var(--color-text-secondary)" }}>
              {info.limitations_note}
            </p>
            <ul style={{ margin: 0, paddingLeft: "1.25rem", color: "var(--color-text-secondary)" }}>
              <li>
                <strong>Early-Prediction Scope:</strong> Excluding{" "}
                <code>G1</code> and <code>G2</code> tests prediction without
                prior term grades, which limits achievable R².
              </li>
              <li>
                <strong>Small Sample Size:</strong> Trained on 395 Mathematics
                records from two Portuguese secondary schools (2005–2006).
              </li>
              <li>
                <strong>Bounded Output Contract:</strong> Inference outputs are
                clamped to <code>[0.0, 20.0]</code> to match the grading scale.
              </li>
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
