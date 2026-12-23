import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import featureSchema from "../../../ml/artifacts/feature_schema.json";
import Layout from "../components/Layout";
import {
  DEFAULT_STUDENT_FORM,
  FORM_SECTIONS,
  normalizeStudentPayload,
} from "../constants/studentFeatures";
import AboutModelPage from "../pages/AboutModelPage";
import AnalyticsPage from "../pages/AnalyticsPage";
import DashboardPage from "../pages/DashboardPage";
import HistoryPage from "../pages/HistoryPage";
import PredictPage from "../pages/PredictPage";
import ResultPage from "../pages/ResultPage";
import * as api from "../services/api";

vi.mock("recharts", () => ({
  ResponsiveContainer: ({ children }) => <div>{children}</div>,
  BarChart: ({ data = [], children }) => (
    <div data-testid="mock-bar-chart">
      {data.map((row, idx) => (
        <div key={idx}>{Object.values(row).join(" | ")}</div>
      ))}
      {children}
    </div>
  ),
  Bar: () => null,
  CartesianGrid: () => null,
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
}));

vi.mock("../services/api", async () => {
  const actual = await vi.importActual("../services/api");
  return {
    ...actual,
    getHealth: vi.fn(),
    getModelInfo: vi.fn(),
    createPrediction: vi.fn(),
    getPredictions: vi.fn(),
    getPredictionById: vi.fn(),
    deletePrediction: vi.fn(),
  };
});

beforeEach(() => {
  vi.clearAllMocks();
  globalThis.ResizeObserver = class {
    observe() {}
    unobserve() {}
    disconnect() {}
  };
});

describe("EduPredict Frontend Pages", () => {
  it("exposes all 30 exact model features with expected payload types", () => {
    const expectedFeatures = featureSchema.all_features;
    const fieldNames = FORM_SECTIONS.flatMap((s) => s.fields.map((f) => f.name));
    expect(fieldNames).toHaveLength(30);
    expect(new Set(fieldNames)).toEqual(new Set(expectedFeatures));
    expect(fieldNames).not.toContain("G1");
    expect(fieldNames).not.toContain("G2");

    const normalized = normalizeStudentPayload({
      ...DEFAULT_STUDENT_FORM,
      age: "18",
      studytime: "3",
      failures: "1",
      absences: "6",
    });

    for (const numCol of featureSchema.numerical_features) {
      expect(typeof normalized[numCol]).toBe("number");
    }
    for (const catCol of featureSchema.categorical_features) {
      expect(typeof normalized[catCol]).toBe("string");
    }
    expect(featureSchema.numerical_features).toHaveLength(13);
    expect(featureSchema.categorical_features).toHaveLength(17);
    expect(new Set(Object.keys(normalized))).toEqual(new Set(expectedFeatures));
  });

  it("validates Student Prediction Form inputs before calling API", async () => {
    render(
      <MemoryRouter initialEntries={["/predict"]}>
        <PredictPage />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByLabelText("Student Age"), {
      target: { value: "10" },
    });
    fireEvent.click(screen.getByRole("button", { name: /predict final score/i }));

    expect(
      await screen.findByText(/Student Age must be between 15 and 22/i)
    ).toBeInTheDocument();
    expect(api.createPrediction).not.toHaveBeenCalled();
  });

  it("submits valid form, shows loading state, and renders Prediction Result", async () => {
    const mockRecord = {
      id: "11111111-1111-1111-1111-111111111111",
      predicted_score: 13.45,
      model_version: "1.0.0",
      created_at: "2026-12-22T12:00:00Z",
      student_features: {
        age: 17,
        sex: "F",
        studytime: 2,
        failures: 0,
        absences: 4,
      },
    };

    let resolveCreate;
    api.createPrediction.mockImplementation(
      () =>
        new Promise((resolve) => {
          resolveCreate = resolve;
        })
    );
    api.getModelInfo.mockResolvedValue({
      algorithm: "GradientBoostingRegressor",
      model_version: "1.0.0",
    });

    render(
      <MemoryRouter initialEntries={["/predict"]}>
        <Layout>
          <Routes>
            <Route path="/predict" element={<PredictPage />} />
            <Route path="/result/:id" element={<ResultPage />} />
          </Routes>
        </Layout>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: /predict final score/i }));
    expect(await screen.findByText(/Generating prediction/i)).toBeInTheDocument();
    expect(api.createPrediction).toHaveBeenCalledTimes(1);

    resolveCreate(mockRecord);

    expect(await screen.findByText("13.45")).toBeInTheDocument();
    expect(screen.getByText(/Moderate-High Projected Range/i)).toBeInTheDocument();
    expect(screen.getByText(/illustrative advisory interpretations/i)).toBeInTheDocument();
    expect(await screen.findByText("GradientBoostingRegressor")).toBeInTheDocument();
  });

  it("loads Result page directly by ID without router state and handles unavailable model metadata", async () => {
    const mockRecord = {
      id: "22222222-2222-2222-2222-222222222222",
      predicted_score: 8.5,
      model_version: "1.0.0",
      created_at: "2026-12-22T12:00:00Z",
      student_features: {
        age: 18,
        sex: "M",
        studytime: 1,
        failures: 2,
        absences: 10,
      },
    };

    api.getPredictionById.mockResolvedValue(mockRecord);
    api.getModelInfo.mockRejectedValue(new Error("Metadata unavailable"));

    render(
      <MemoryRouter initialEntries={["/result/22222222-2222-2222-2222-222222222222"]}>
        <Routes>
          <Route path="/result/:id" element={<ResultPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("8.50")).toBeInTheDocument();
    expect(screen.getByText(/Additional Support May Help/i)).toBeInTheDocument();
    expect(screen.getByText("v1.0.0")).toBeInTheDocument();
    expect(screen.getByText("Not available")).toBeInTheDocument();
  });

  it("renders Dashboard with limited-average KPI label, error state, and Retry recovery", async () => {
    api.getPredictions.mockRejectedValueOnce(new Error("Network Error"));
    api.getHealth.mockResolvedValue({ status: "healthy", model_version: "1.0.0" });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    expect(await screen.findByRole("alert")).toHaveTextContent("Network Error");

    api.getPredictions.mockResolvedValueOnce({
      items: [
        {
          id: "33333333-3333-3333-3333-333333333333",
          predicted_score: 12.0,
          model_version: "1.0.0",
          created_at: "2026-12-22T12:00:00Z",
          student_features: { age: 17, studytime: 2, failures: 0, absences: 4 },
        },
      ],
      total: 1,
      limit: 50,
      offset: 0,
    });

    fireEvent.click(screen.getByRole("button", { name: /retry/i }));

    expect(
      await screen.findByText(/Average of Latest 50 Predictions/i)
    ).toBeInTheDocument();
    expect(screen.getByText("12.00 / 20")).toBeInTheDocument();
  });

  it("renders Analytics with explicit 200-record scope, predicted-value notice, and excludes missing studytime groups", async () => {
    api.getPredictions.mockResolvedValue({
      items: [
        {
          id: "44444444-4444-4444-4444-444444444444",
          predicted_score: 14.0,
          model_version: "1.0.0",
          created_at: "2026-12-22T12:00:00Z",
          student_features: { studytime: 2, failures: 0 },
        },
      ],
      total: 1,
      limit: 200,
      offset: 0,
    });

    render(
      <MemoryRouter>
        <AnalyticsPage />
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/Based on the latest 200 stored predictions/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/model-predicted G3 scores/i)).toBeInTheDocument();
    expect(screen.getByText("14.00 / 20")).toBeInTheDocument();

    // Only studytime Level 2 has a record; Levels 1, 3, 4 must not appear as zero-score groups
    expect(screen.getByText("Level 2 | 14")).toBeInTheDocument();
    expect(screen.queryByText(/Level 1/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Level 3/)).not.toBeInTheDocument();
    expect(screen.queryByText(/Level 4/)).not.toBeInTheDocument();

    // All five decimal-accurate score distribution intervals are rendered
    expect(screen.getByText(/0 to <5/)).toBeInTheDocument();
    expect(screen.getByText(/5 to <10/)).toBeInTheDocument();
    expect(screen.getByText(/10 to <14/)).toBeInTheDocument();
    expect(screen.getByText(/14 to <17/)).toBeInTheDocument();
    expect(screen.getByText(/17 to 20/)).toBeInTheDocument();
  });

  it("handles initial History API error without showing empty state, and recovers on Retry", async () => {
    api.getPredictions.mockRejectedValueOnce(new Error("History load failed"));

    render(
      <MemoryRouter>
        <HistoryPage />
      </MemoryRouter>
    );

    expect(await screen.findByRole("alert")).toHaveTextContent("History load failed");
    expect(screen.queryByText(/Prediction History is Empty/i)).not.toBeInTheDocument();

    api.getPredictions.mockResolvedValueOnce({
      items: [],
      total: 0,
      limit: 10,
      offset: 0,
    });
    fireEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(await screen.findByText(/Prediction History is Empty/i)).toBeInTheDocument();
  });

  it("supports History pagination, sorting, failed deletion preservation, and non-first page last-item deletion", async () => {
    let currentItems = Array.from({ length: 11 }, (_, idx) => ({
      id: `aaaaaaaa-0000-0000-0000-${String(idx).padStart(12, "0")}`,
      predicted_score: 10 + idx * 0.5,
      model_version: "1.0.0",
      created_at: "2026-12-22T12:00:00Z",
      student_features: { age: 17, studytime: 2, failures: 0, absences: 4 },
    }));

    api.getPredictions.mockImplementation(async ({ limit, offset, sortOrder }) => {
      const ordered = sortOrder === "asc" ? [...currentItems].reverse() : currentItems;
      return {
        items: ordered.slice(offset, offset + limit),
        total: ordered.length,
        limit,
        offset,
      };
    });

    render(
      <MemoryRouter>
        <HistoryPage />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Page 1 of 2 \(11 total records\)/i)).toBeInTheDocument();

    // Navigate to Next page (page 2 has 1 item: 15.00)
    fireEvent.click(screen.getByRole("button", { name: /^Next$/i }));
    expect(await screen.findByText(/Page 2 of 2 \(11 total records\)/i)).toBeInTheDocument();
    expect(screen.getByText("15.00")).toBeInTheDocument();

    // Failed deletion shows error alert and preserves the record
    api.deletePrediction.mockRejectedValueOnce(new Error("Delete failed"));
    fireEvent.click(screen.getByRole("button", { name: /delete/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Delete failed");
    expect(screen.getByText("15.00")).toBeInTheDocument();

    // Successful deletion of the only record on page 2 returns to page 1 with 10 total records
    const targetId = currentItems[10].id;
    api.deletePrediction.mockImplementationOnce(async (id) => {
      currentItems = currentItems.filter((item) => item.id !== id);
      return { deleted: true, id };
    });
    fireEvent.click(screen.getByRole("button", { name: /delete/i }));

    await waitFor(() => {
      expect(api.deletePrediction).toHaveBeenCalledWith(targetId);
    });
    expect(await screen.findByText(/Page 1 of 1 \(10 total records\)/i)).toBeInTheDocument();
    expect(screen.queryByText("15.00")).not.toBeInTheDocument();

    // Change sort order resets offset to 0
    fireEvent.change(screen.getByLabelText(/Sort order/i), {
      target: { value: "asc" },
    });
    await waitFor(() => {
      expect(api.getPredictions).toHaveBeenCalledWith({
        limit: 10,
        offset: 0,
        sortOrder: "asc",
      });
    });
  });

  it("renders live model metrics and handles API error retry on About Model page", async () => {
    api.getModelInfo.mockRejectedValueOnce(new Error("Backend down"));

    render(
      <MemoryRouter>
        <AboutModelPage />
      </MemoryRouter>
    );

    expect(await screen.findByRole("alert")).toHaveTextContent("Backend down");

    api.getModelInfo.mockResolvedValueOnce({
      model_name: "EduPredict Student Performance Regressor",
      model_version: "1.0.0",
      algorithm: "GradientBoostingRegressor",
      best_params: { learning_rate: 0.03, max_depth: 2 },
      target: "G3",
      excluded_features: ["G1", "G2"],
      dataset: {
        source: "UCI Student Performance (student-mat.csv)",
        total_rows: 395,
        train_rows: 316,
        test_rows: 79,
      },
      model_selection_cv_metrics: { cv_rmse_mean: 3.9264, cv_r2_mean: 0.2168 },
      test_metrics: { mae: 3.3199, mse: 16.4484, rmse: 4.0557, r2: 0.1978 },
      baseline_test_metrics: { rmse: 4.5502, mae: 3.6459 },
      limitations_note: "G1 and G2 are excluded from the primary model.",
    });

    fireEvent.click(screen.getByRole("button", { name: /retry/i }));

    expect(await screen.findByText("GradientBoostingRegressor")).toBeInTheDocument();
    expect(screen.getByText("4.0557")).toBeInTheDocument();
    expect(screen.getByText("G1, G2")).toBeInTheDocument();
  });
});
