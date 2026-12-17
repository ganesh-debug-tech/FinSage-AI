import apiClient from "./api.js";

export function fetchTransactions(params) {
  return apiClient.get("/transactions", { params }).then((response) => response.data);
}

export function fetchTransactionCategories() {
  return apiClient
    .get("/transactions/categories")
    .then((response) => response.data);
}

export function createTransaction(payload) {
  return apiClient
    .post("/transactions", payload)
    .then((response) => response.data);
}

export function updateTransaction(id, payload) {
  return apiClient
    .put(`/transactions/${id}`, payload)
    .then((response) => response.data);
}

export function deleteTransaction(id) {
  return apiClient.delete(`/transactions/${id}`);
}

export function suggestCategory({ description, transactionType }) {
  const params = { description };
  if (transactionType) params.transaction_type = transactionType;
  return apiClient
    .get("/transactions/suggest-category", { params })
    .then((response) => response.data);
}

export function importTransactions(csvText) {
  return apiClient
    .post("/transactions/import", { csv_text: csvText })
    .then((response) => response.data);
}

export async function exportTransactionsCsv(params) {
  const response = await apiClient.get("/reports/transactions.csv", {
    params,
    responseType: "blob",
  });
  const disposition = response.headers?.["content-disposition"] ?? "";
  const match = /filename="?([^";]+)"?/.exec(disposition);
  return {
    blob: response.data,
    filename: match?.[1] ?? "transactions.csv",
  };
}
