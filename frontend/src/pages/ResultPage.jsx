import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import {
  interpretPredictedScore,
  SCORE_BAND_NOTE,
} from "../constants/studentFeatures";
import {
  extractApiError,
  getModelInfo,
  getPredictionById,
} from "../services/api";

export default function ResultPage() {
  const { id } = useParams();
  const location = useLocation();
  const initialPrediction = location.state?.prediction || null;

  const [prediction, setPrediction] = useState(initialPrediction);
  const [modelInfo, setModelInfo] = useState(null);
  const [loading, setLoading] = useState(!initialPrediction);
  const [error, setError] = useState("");

  const loadResult = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [predData, infoData] = await Promise.all([
        initialPrediction && initialPrediction.id === id
          ? Promise.resolve(initialPrediction)
          : getPredictionById(id),
        getModelInfo().catch(() => null),
      ]);
      setPrediction(predData);
      setModelInfo(infoData);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [id, initialPrediction]);

  useEffect(() => {
    loadResult();
  }, [loadResult]);

  if (loading) {
    return <LoadingSpinner message="Loading prediction result..." />;
  }

  if (error) {
    return (
      <div>
        <ErrorAlert message={error} onRetry={loadResult} />
        <Link to="/predict" className="btn btn-primary">
          Back to Prediction Form
        </Link>
      </div>
    );
  }

  if (!prediction) return null;

  const score = Number(prediction.predicted_score);
  const band = interpretPredictedScore(score);
  const features = prediction.student_features || {};

  return (
    <div>
      <div className="page-header-row">
        <div className="page-header" style={{ marginBottom: 0 }}>
          <h1 className="page-title">Prediction Result</h1>
          <p className="page-subtitle">
            Prediction ID: <span className="mono">{prediction.id}</span>
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
          <Link to="/predict" className="btn btn-primary">
            Predict Another
          </Link>
          <Link to="/history" className="btn btn-secondary">
            View History
          </Link>
        </div>
      </div>

      <section className="result-hero">
        <div>
          <div className="stat-label">Predicted Final Grade (G3)</div>
          <div className="result-score">
            {score.toFixed(2)} <span className="result-scale">/ 20</span>
          </div>
          <div style={{ marginTop: "0.6rem" }}>
            <span className={`badge badge-${band.tone}`}>{band.label}</span>
          </div>
          <p className="form-helper" style={{ marginTop: "0.45rem", marginBottom: 0 }}>
            {SCORE_BAND_NOTE}
          </p>
        </div>

        <div style={{ maxWidth: "460px" }}>
          <p style={{ margin: "0 0 0.5rem", fontWeight: 600 }}>
            Advisory Estimate Notice
          </p>
          <p style={{ margin: 0, fontSize: "0.9rem", color: "var(--color-text-secondary)" }}>
            This score is a statistical estimate generated from early
            demographic and behavioral attributes (without G1/G2 grades). It is
            intended for academic support awareness, not as a guaranteed final
            outcome.
          </p>
        </div>
      </section>

      <div className="grid-2" style={{ marginBottom: "1.25rem" }}>
        <section className="card">
          <h2 className="section-title">Model Information</h2>
          <div className="kv-grid">
            <div className="kv-item">
              <div className="kv-key">Model Version</div>
              <div className="kv-val">v{prediction.model_version}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Algorithm</div>
              <div className="kv-val">{modelInfo?.algorithm || "Not available"}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Created At</div>
              <div className="kv-val">
                {new Date(prediction.created_at).toLocaleString()}
              </div>
            </div>
          </div>
        </section>

        <section className="card">
          <h2 className="section-title">Key Profile Highlights</h2>
          <div className="kv-grid">
            <div className="kv-item">
              <div className="kv-key">Age / Sex</div>
              <div className="kv-val">
                {features.age} / {features.sex}
              </div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Study Time</div>
              <div className="kv-val">Level {features.studytime}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Past Failures</div>
              <div className="kv-val">{features.failures}</div>
            </div>
            <div className="kv-item">
              <div className="kv-key">Absences</div>
              <div className="kv-val">{features.absences}</div>
            </div>
          </div>
        </section>
      </div>

      <section className="card">
        <h2 className="section-title">Submitted Student Input Snapshot</h2>
        <p className="section-desc">
          All 30 features saved with this prediction for reproducibility.
        </p>
        <div className="kv-grid">
          {Object.entries(features).map(([key, val]) => (
            <div key={key} className="kv-item">
              <div className="kv-key">{key}</div>
              <div className="kv-val">{String(val)}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
