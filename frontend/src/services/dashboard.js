import apiClient from "./api.js";

export function fetchDashboardSummary(params) {
  return apiClient
    .get("/dashboard/summary", { params })
    .then((response) => response.data);
}

export function fetchDashboardCharts(params) {
  return apiClient
    .get("/dashboard/charts", { params })
    .then((response) => response.data);
}
