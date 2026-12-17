import apiClient from "./api.js";

export function fetchExpenseForecast(params) {
  return apiClient
    .get("/analytics/forecast", { params })
    .then((response) => response.data);
}

export function fetchAnomalies(params) {
  return apiClient
    .get("/analytics/anomalies", { params })
    .then((response) => response.data);
}

export function fetchFinancialHealth(params) {
  return apiClient
    .get("/analytics/health", { params })
    .then((response) => response.data);
}

export function fetchSubscriptions() {
  return apiClient
    .get("/analytics/subscriptions")
    .then((response) => response.data);
}

export function fetchMonthlyReport(params) {
  return apiClient
    .get("/reports/monthly", { params })
    .then((response) => response.data);
}
