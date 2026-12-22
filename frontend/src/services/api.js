import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 15000,
});

export function extractApiError(error) {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (Array.isArray(detail)) {
      return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
    }
    return String(detail);
  }
  return error?.message || "An unexpected network error occurred.";
}

export async function getHealth() {
  const { data } = await apiClient.get("/health");
  return data;
}

export async function getModelInfo() {
  const { data } = await apiClient.get("/model/info");
  return data;
}

export async function createPrediction(studentFeatures) {
  const { data } = await apiClient.post("/predict", studentFeatures);
  return data;
}

export async function getPredictions({
  limit = 50,
  offset = 0,
  sortOrder = "desc",
} = {}) {
  const { data } = await apiClient.get("/predictions", {
    params: { limit, offset, sort_order: sortOrder },
  });
  return data;
}

export async function getPredictionById(id) {
  const { data } = await apiClient.get(`/predictions/${id}`);
  return data;
}

export async function deletePrediction(id) {
  const { data } = await apiClient.delete(`/predictions/${id}`);
  return data;
}
