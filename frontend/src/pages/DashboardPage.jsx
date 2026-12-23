import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import StatCard from "../components/StatCard";
import {
  interpretPredictedScore,
  SCORE_BAND_NOTE,
} from "../constants/studentFeatures";
import { extractApiError, getHealth, getPredictions } from "../services/api";

export default function DashboardPage() {
  const [predictions, setPredictions] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [predRes, healthRes] = await Promise.all([
        getPredictions({ limit: 50, offset: 0, sortOrder: "desc" }),
        getHealth().catch(() => null),
      ]);
      setPredictions(predRes.items || []);
      setTotalCount(predRes.total ?? 0);
      setHealth(healthRes);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const averageScore = useMemo(() => {
    if (!predictions.length) return "—";
    const sum = predictions.reduce(
      (acc, item) => acc + Number(item.predicted_score || 0),
      0
    );
    return (sum / predictions.length).toFixed(2);
  }, [predictions]);

  const recentChartData = useMemo(() => {
    return predictions
      .slice(0, 8)
      .reverse()
      .map((item, idx) => ({
        name: `#${idx + 1}`,
        score: Number(item.predicted_score),
      }));
  }, [predictions]);

  return (
    <div>
      <div className="page-header-row">
        <div className="page-header" style={{ marginBottom: 0 }}>
          <h1 className="page-title">EduPredict Dashboard</h1>
          <p className="page-subtitle">
            Early-prediction intelligence for secondary Mathematics performance
            (G3 on a 0–20 scale, excluding G1 &amp; G2).
          </p>
        </div>
        <Link to="/predict" className="btn btn-primary">
          + New Prediction
        </Link>
      </div>

      {loading && <LoadingSpinner message="Loading dashboard metrics..." />}
      {!loading && error && <ErrorAlert message={error} onRetry={loadDashboard} />}

      {!loading && !error && (
        <>
          <div className="stats-grid">
            <StatCard
              label="Total Predictions"
              value={totalCount}
              helper="Stored in PostgreSQL history"
            />
            <StatCard
              label="Average of Latest 50 Predictions"
              value={averageScore === "—" ? "—" : `${averageScore} / 20`}
              helper={`Mean across ${predictions.length} latest fetched record${predictions.length === 1 ? "" : "s"}`}
            />
            <StatCard
              label="Active Model"
              value={health?.model_version ? `v${health.model_version}` : "—"}
              helper={
                health?.status === "healthy"
                  ? "API & Database healthy"
                  : "Check backend health"
              }
            />
          </div>

          {predictions.length === 0 ? (
            <EmptyState
              title="No Predictions Recorded Yet"
              description="Submit a student profile to generate your first predicted final grade (G3) and populate dashboard analytics."
              action={
                <Link to="/predict" className="btn btn-primary">
                  Create First Prediction
                </Link>
              }
            />
          ) : (
            <div className="grid-2">
              <section className="card">
                <h2 className="section-title">Recent Predicted Scores</h2>
                <p className="section-desc">
                  Latest predicted G3 values (statistical estimates, not actual
                  final grades).
                </p>
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={recentChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="name" />
                      <YAxis domain={[0, 20]} />
                      <Tooltip />
                      <Bar
                        dataKey="score"
                        name="Predicted G3"
                        fill="#4f46e5"
                        radius={[6, 6, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="card">
                <div className="page-header-row" style={{ marginBottom: "0.75rem" }}>
                  <div>
                    <h2 className="section-title">Recent Activity</h2>
                    <p className="section-desc" style={{ marginBottom: 0 }}>
                      Most recent 5 predictions
                    </p>
                  </div>
                  <Link to="/history" className="btn btn-secondary">
                    View All
                  </Link>
                </div>
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Predicted G3</th>
                        <th>Band</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {predictions.slice(0, 5).map((item) => {
                        const band = interpretPredictedScore(item.predicted_score);
                        return (
                          <tr key={item.id}>
                            <td>
                              {new Date(item.created_at).toLocaleDateString()}
                            </td>
                            <td>
                              <strong>
                                {Number(item.predicted_score).toFixed(2)}
                              </strong>{" "}
                              / 20
                            </td>
                            <td>
                              <span className={`badge badge-${band.tone}`}>
                                {band.label}
                              </span>
                            </td>
                            <td>
                              <Link
                                to={`/result/${item.id}`}
                                state={{ prediction: item }}
                                className="btn btn-secondary"
                                style={{ padding: "0.3rem 0.65rem", fontSize: "0.82rem" }}
                              >
                                View
                              </Link>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                <p className="form-helper" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
                  {SCORE_BAND_NOTE}
                </p>
              </section>
            </div>
          )}
        </>
      )}
    </div>
  );
}
