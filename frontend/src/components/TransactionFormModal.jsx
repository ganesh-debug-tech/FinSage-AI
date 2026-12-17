import { useEffect, useState } from "react";

import { getApiErrorMessage } from "../services/api.js";
import {
  createTransaction,
  suggestCategory,
  updateTransaction,
} from "../services/transactions.js";
import { todayISO } from "../utils/format.js";
import FormField from "./FormField.jsx";

const emptyForm = {
  transaction_type: "expense",
  amount: "",
  category: "",
  description: "",
  transaction_date: todayISO(),
};

export default function TransactionFormModal({
  open,
  initial,
  categories,
  onClose,
  onSaved,
}) {
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [suggesting, setSuggesting] = useState(false);
  const [suggestionNote, setSuggestionNote] = useState("");

  const isEditing = Boolean(initial);

  useEffect(() => {
    if (!open) return;
    setForm(
      initial
        ? {
            transaction_type: initial.transaction_type,
            amount: String(initial.amount),
            category: initial.category ?? "",
            description: initial.description ?? "",
            transaction_date: initial.transaction_date,
          }
        : emptyForm
    );
    setError("");
    setSaving(false);
    setSuggesting(false);
    setSuggestionNote("");
  }, [open, initial]);

  useEffect(() => {
    if (!open) return undefined;
    function handleKey(event) {
      if (event.key === "Escape" && !saving) onClose();
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, saving, onClose]);

  if (!open) return null;

  const isIncome = form.transaction_type === "income";
  const categoryOptions = isIncome
    ? categories.income_categories ?? []
    : categories.expense_categories ?? [];
  const options = categoryOptions.includes(form.category) || !form.category
    ? categoryOptions
    : [form.category, ...categoryOptions];

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  function switchType(transactionType) {
    setForm((current) => ({
      ...current,
      transaction_type: transactionType,
      category: "",
    }));
    setSuggestionNote("");
  }

  async function handleSuggest() {
    const description = form.description.trim();
    if (!description) {
      setSuggestionNote("Add a description first to get a suggestion.");
      return;
    }
    setSuggesting(true);
    setSuggestionNote("");
    try {
      const result = await suggestCategory({
        description,
        transactionType: form.transaction_type,
      });
      setForm((current) => ({ ...current, category: result.category }));
      setSuggestionNote(
        `Suggested ${result.category} via ${result.method} (${Math.round(
          result.confidence * 100
        )}% confidence).`
      );
    } catch (err) {
      setSuggestionNote(
        getApiErrorMessage(err, "Unable to suggest a category right now.")
      );
    } finally {
      setSuggesting(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (!form.amount || Number(form.amount) <= 0) {
      setError("Enter an amount greater than zero.");
      return;
    }

    const payload = {
      amount: form.amount,
      transaction_type: form.transaction_type,
      category: form.category || null,
      description: form.description.trim() || null,
      transaction_date: form.transaction_date,
    };

    setSaving(true);
    try {
      if (isEditing) {
        await updateTransaction(initial.id, payload);
      } else {
        await createTransaction(payload);
      }
      onSaved();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save the transaction."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/70 p-4 backdrop-blur-sm sm:items-center"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !saving) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="transaction-modal-title"
        className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-white/10 bg-ink-900 p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
              {isEditing ? "Edit transaction" : "New transaction"}
            </p>
            <h2
              id="transaction-modal-title"
              className="mt-1 text-xl font-bold text-white"
            >
              {isEditing ? "Update this record" : "Record money movement"}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={saving}
            aria-label="Close"
            className="rounded-lg px-2 py-1 text-slate-400 transition hover:bg-white/5 hover:text-white disabled:opacity-50"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
          {error && (
            <p
              role="alert"
              className="rounded-xl border border-rose-400/20 bg-rose-400/5 px-3 py-2 text-sm text-rose-300"
            >
              {error}
            </p>
          )}

          <div className="grid grid-cols-2 gap-2 rounded-xl bg-ink-850 p-1">
            <button
              type="button"
              onClick={() => switchType("expense")}
              className={
                isIncome
                  ? "rounded-lg px-3 py-2 text-sm font-semibold text-slate-400 transition hover:text-slate-200"
                  : "rounded-lg bg-rose-400/15 px-3 py-2 text-sm font-semibold text-rose-300"
              }
            >
              Expense
            </button>
            <button
              type="button"
              onClick={() => switchType("income")}
              className={
                isIncome
                  ? "rounded-lg bg-mint-400/15 px-3 py-2 text-sm font-semibold text-mint-400"
                  : "rounded-lg px-3 py-2 text-sm font-semibold text-slate-400 transition hover:text-slate-200"
              }
            >
              Income
            </button>
          </div>

          <FormField
            id="amount"
            name="amount"
            type="number"
            label="Amount (INR)"
            min="0.01"
            step="0.01"
            inputMode="decimal"
            placeholder="0.00"
            value={form.amount}
            onChange={updateField}
            required
          />

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="category"
                className="mb-1.5 block text-sm font-medium text-slate-300"
              >
                Category
              </label>
              <select
                id="category"
                name="category"
                value={form.category}
                onChange={updateField}
                className="w-full rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 text-sm text-white outline-none transition focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
              >
                <option value="">Auto-detect</option>
                {options.map((category) => (
                  <option key={category} value={category}>
                    {category}
                  </option>
                ))}
              </select>
              <p className="mt-1.5 text-xs text-slate-500">
                Leave on Auto-detect to classify from the description.
              </p>
            </div>

            <FormField
              id="transaction_date"
              name="transaction_date"
              type="date"
              label="Date"
              value={form.transaction_date}
              onChange={updateField}
              required
            />
          </div>

          <FormField
            id="description"
            name="description"
            type="text"
            label="Description (optional)"
            maxLength={255}
            placeholder="e.g. Uber ride to office"
            value={form.description}
            onChange={updateField}
          />

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleSuggest}
              disabled={suggesting}
              className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-brand-300 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {suggesting ? "Thinking…" : "Suggest category"}
            </button>
            {suggestionNote && (
              <p className="text-xs text-slate-500">{suggestionNote}</p>
            )}
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={saving}
              className="rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:bg-white/10 disabled:opacity-60"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {saving && (
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
              )}
              {saving ? "Saving…" : isEditing ? "Save changes" : "Add transaction"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
