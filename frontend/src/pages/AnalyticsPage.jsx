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
import { extractApiError, getPredictions } from "../services/api";

export default function AnalyticsPage() {
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getPredictions({ limit: 200, offset: 0, sortOrder: "desc" });
      setPredictions(data.items || []);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const stats = useMemo(() => {
    if (!predictions.length) {
      return { avg: "—", min: "—", max: "—" };
    }
    const scores = predictions.map((p) => Number(p.predicted_score));
    const sum = scores.reduce((a, b) => a + b, 0);
    return {
      avg: (sum / scores.length).toFixed(2),
      min: Math.min(...scores).toFixed(2),
      max: Math.max(...scores).toFixed(2),
    };
  }, [predictions]);

  const scoreDistribution = useMemo(() => {
    const bins = [
      { range: "0 to <5", count: 0 },
      { range: "5 to <10", count: 0 },
      { range: "10 to <14", count: 0 },
      { range: "14 to <17", count: 0 },
      { range: "17 to 20", count: 0 },
    ];
    for (const item of predictions) {
      const s = Number(item.predicted_score);
      if (s < 5) bins[0].count += 1;
      else if (s < 10) bins[1].count += 1;
      else if (s < 14) bins[2].count += 1;
      else if (s < 17) bins[3].count += 1;
      else bins[4].count += 1;
    }
    return bins;
  }, [predictions]);

  const avgByStudyTime = useMemo(() => {
    const groups = { 1: [], 2: [], 3: [], 4: [] };
    for (const item of predictions) {
      const st = item.student_features?.studytime;
      if (groups[st]) groups[st].push(Number(item.predicted_score));
    }
    return Object.entries(groups)
      .filter(([, scores]) => scores.length > 0)
      .map(([level, scores]) => ({
        studytime: `Level ${level}`,
        avgPredicted: Number(
          (scores.reduce((a, b) => a + b, 0) / scores.length).toFixed(2)
        ),
      }));
  }, [predictions]);

  const avgByFailures = useMemo(() => {
    const groups = { 0: [], 1: [], 2: [], 3: [], 4: [] };
    for (const item of predictions) {
      const f = item.student_features?.failures;
      if (groups[f] !== undefined) groups[f].push(Number(item.predicted_score));
    }
    return Object.entries(groups)
      .filter(([, scores]) => scores.length > 0)
      .map(([failures, scores]) => ({
        failures: `${failures} fail`,
        avgPredicted: Number(
          (scores.reduce((a, b) => a + b, 0) / scores.length).toFixed(2)
        ),
      }));
  }, [predictions]);

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Analytics Dashboard</h1>
        <p className="page-subtitle">
          Based on the latest 200 stored predictions.
        </p>
      </div>

      <div className="alert alert-info" role="note">
        <div>
          <strong>Predicted Values Notice:</strong> All charts below display{" "}
          <strong>model-predicted G3 scores</strong> from saved prediction
          history, not actual recorded final exam grades.
        </div>
      </div>

      {loading && <LoadingSpinner message="Loading prediction analytics..." />}
      {!loading && error && <ErrorAlert message={error} onRetry={loadAnalytics} />}

      {!loading && !error && predictions.length === 0 && (
        <EmptyState
          title="No Analytics Data Yet"
          description="Generate one or more predictions to view score distributions and feature breakdowns."
          action={
            <Link to="/predict" className="btn btn-primary">
              Go to Prediction Form
            </Link>
          }
        />
      )}

      {!loading && !error && predictions.length > 0 && (
        <>
          <div className="stats-grid">
            <StatCard
              label="Predictions Analyzed"
              value={predictions.length}
              helper="Latest 200 stored predictions max"
            />
            <StatCard label="Average Predicted G3" value={`${stats.avg} / 20`} />
            <StatCard label="Min / Max Predicted" value={`${stats.min} – ${stats.max}`} />
          </div>

          <div className="grid-2" style={{ marginBottom: "1.25rem" }}>
            <section className="card">
              <h2 className="section-title">Predicted Score Distribution</h2>
              <p className="section-desc">Count of predictions per G3 band (0–20)</p>
              <div className="chart-box">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={scoreDistribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="range" />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" name="Predictions" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="card">
              <h2 className="section-title">Average Predicted G3 by Study Time</h2>
              <p className="section-desc">
                Mean predicted score across study time levels with recorded predictions
              </p>
              {avgByStudyTime.length === 0 ? (
                <p className="form-helper">No study-time group data available.</p>
              ) : (
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={avgByStudyTime}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="studytime" />
                      <YAxis domain={[0, 20]} />
                      <Tooltip />
                      <Bar dataKey="avgPredicted" name="Avg Predicted G3" fill="#0d9488" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
          </div>

          <section className="card">
            <h2 className="section-title">Average Predicted G3 by Past Failures</h2>
            <p className="section-desc">Mean predicted score grouped by recorded past failures</p>
            <div className="chart-box">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={avgByFailures}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="failures" />
                  <YAxis domain={[0, 20]} />
                  <Tooltip />
                  <Bar dataKey="avgPredicted" name="Avg Predicted G3" fill="#7c3aed" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
