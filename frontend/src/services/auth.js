import apiClient from "./api.js";

export function loginDemoUser() {
  return apiClient.post("/auth/demo").then((response) => response.data);
}

export function fetchCurrentUser() {
  return apiClient.get("/auth/me").then((response) => response.data);
}
