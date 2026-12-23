import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState";
import ErrorAlert from "../components/ErrorAlert";
import LoadingSpinner from "../components/LoadingSpinner";
import {
  deletePrediction,
  extractApiError,
  getPredictions,
} from "../services/api";

const PAGE_SIZE = 10;

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [sortOrder, setSortOrder] = useState("desc");
  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState("");

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await getPredictions({
        limit: PAGE_SIZE,
        offset,
        sortOrder,
      });
      setItems(res.items || []);
      setTotal(res.total ?? 0);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [offset, sortOrder]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  function handleSortChange(nextSort) {
    setOffset(0);
    setSortOrder(nextSort);
  }

  async function handleDelete(id) {
    setDeletingId(id);
    setError("");
    try {
      await deletePrediction(id);
      if (items.length === 1 && offset > 0) {
        setOffset((prev) => Math.max(0, prev - PAGE_SIZE));
      } else {
        await loadHistory();
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setDeletingId(null);
    }
  }

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;
  const hasPrev = offset > 0;
  const hasNext = offset + PAGE_SIZE < total;

  return (
    <div>
      <div className="page-header-row">
        <div className="page-header" style={{ marginBottom: 0 }}>
          <h1 className="page-title">Prediction History</h1>
          <p className="page-subtitle">
            {total} stored prediction{total === 1 ? "" : "s"} in PostgreSQL.
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.65rem", alignItems: "center", flexWrap: "wrap" }}>
          <label htmlFor="history-sort" className="form-label" style={{ margin: 0 }}>
            Sort:
          </label>
          <select
            id="history-sort"
            aria-label="Sort order"
            className="form-control"
            style={{ width: "auto" }}
            value={sortOrder}
            onChange={(e) => handleSortChange(e.target.value)}
          >
            <option value="desc">Newest first</option>
            <option value="asc">Oldest first</option>
          </select>
          <Link to="/predict" className="btn btn-primary">
            + New Prediction
          </Link>
        </div>
      </div>

      {error && <ErrorAlert message={error} onRetry={loadHistory} />}
      {loading && <LoadingSpinner message="Loading prediction history..." />}

      {!loading && !error && items.length === 0 && (
        <EmptyState
          title="Prediction History is Empty"
          description="No predictions are currently stored. Submit a student profile to create one."
          action={
            <Link to="/predict" className="btn btn-primary">
              Create Prediction
            </Link>
          }
        />
      )}

      {!loading && items.length > 0 && (
        <section className="card">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Prediction ID</th>
                  <th>Date</th>
                  <th>Input Summary</th>
                  <th>Predicted Score</th>
                  <th>Model</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => {
                  const f = item.student_features || {};
                  return (
                    <tr key={item.id}>
                      <td className="mono">{item.id.slice(0, 8)}...</td>
                      <td>{new Date(item.created_at).toLocaleString()}</td>
                      <td>
                        Age {f.age}, Study {f.studytime}, Failures {f.failures}, Absences{" "}
                        {f.absences}
                      </td>
                      <td>
                        <strong>{Number(item.predicted_score).toFixed(2)}</strong> / 20
                      </td>
                      <td>
                        <span className="badge badge-primary">
                          v{item.model_version}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: "0.45rem" }}>
                          <Link
                            to={`/result/${item.id}`}
                            state={{ prediction: item }}
                            className="btn btn-secondary"
                            style={{ padding: "0.3rem 0.65rem", fontSize: "0.82rem" }}
                          >
                            View
                          </Link>
                          <button
                            type="button"
                            className="btn btn-danger"
                            style={{ padding: "0.3rem 0.65rem", fontSize: "0.82rem" }}
                            disabled={deletingId === item.id}
                            onClick={() => handleDelete(item.id)}
                          >
                            {deletingId === item.id ? "Deleting..." : "Delete"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div
            className="page-header-row"
            style={{ marginTop: "1rem", marginBottom: 0, alignItems: "center" }}
          >
            <span className="form-helper" style={{ fontSize: "0.85rem" }}>
              Page {currentPage} of {totalPages} ({total} total record{total === 1 ? "" : "s"})
            </span>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={!hasPrev || loading}
                onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
              >
                Previous
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={!hasNext || loading}
                onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
              >
                Next
              </button>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
