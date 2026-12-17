import apiClient from "./api.js";

export function fetchGoals() {
  return apiClient.get("/goals").then((response) => response.data);
}

export function createGoal(payload) {
  return apiClient.post("/goals", payload).then((response) => response.data);
}

export function updateGoal(id, payload) {
  return apiClient.put(`/goals/${id}`, payload).then((response) => response.data);
}

export function deleteGoal(id) {
  return apiClient.delete(`/goals/${id}`);
}
