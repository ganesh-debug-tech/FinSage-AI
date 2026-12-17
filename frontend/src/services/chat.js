import apiClient from "./api.js";

export function sendChatMessage(question) {
  return apiClient.post("/chat", { question }).then((response) => response.data);
}

export function fetchChatHistory(params) {
  return apiClient
    .get("/chat/history", { params })
    .then((response) => response.data);
}
