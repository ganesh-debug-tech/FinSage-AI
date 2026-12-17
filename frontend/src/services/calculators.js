import apiClient from "./api.js";

export function calculateSip(payload) {
  return apiClient
    .post("/calculators/sip", payload)
    .then((response) => response.data);
}

export function calculateDebtPayoff(payload) {
  return apiClient
    .post("/calculators/debt-payoff", payload)
    .then((response) => response.data);
}

export function calculateRoundUp(payload) {
  return apiClient
    .post("/calculators/round-up", payload)
    .then((response) => response.data);
}
