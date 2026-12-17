import apiClient from "./api.js";

export function calculateEmi(payload) {
  return apiClient
    .post("/loans/emi", payload)
    .then((response) => response.data);
}
