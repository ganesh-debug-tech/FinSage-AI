import apiClient from "./api.js";

export function fetchBudgets(params) {
  return apiClient.get("/budgets", { params }).then((response) => response.data);
}

export function createBudget(payload) {
  return apiClient.post("/budgets", payload).then((response) => response.data);
}

export function updateBudget(id, payload) {
  return apiClient
    .put(`/budgets/${id}`, payload)
    .then((response) => response.data);
}

export function deleteBudget(id) {
  return apiClient.delete(`/budgets/${id}`);
}

export function fetchBudgetSuggestions(months = 3) {
  return apiClient
    .get("/budgets/suggestions", { params: { months } })
    .then((response) => response.data);
}
