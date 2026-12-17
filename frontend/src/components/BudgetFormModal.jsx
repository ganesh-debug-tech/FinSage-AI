import { useEffect, useState } from "react";

import { getApiErrorMessage } from "../services/api.js";
import { createBudget, updateBudget } from "../services/budgets.js";
import FormField from "./FormField.jsx";

function periodOf(budget) {
  return `${budget.year}-${String(budget.month).padStart(2, "0")}`;
}

export default function BudgetFormModal({
  open,
  initial,
  categories,
  defaultPeriod,
  onClose,
  onSaved,
}) {
  const [form, setForm] = useState({
    category: "",
    monthly_limit: "",
    period: defaultPeriod,
  });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const isEditing = Boolean(initial);

  useEffect(() => {
    if (!open) return;
    setForm(
      initial
        ? {
            category: initial.category,
            monthly_limit: String(initial.monthly_limit),
            period: periodOf(initial),
          }
        : { category: "", monthly_limit: "", period: defaultPeriod }
    );
    setError("");
    setSaving(false);
  }, [open, initial, defaultPeriod]);

  useEffect(() => {
    if (!open) return undefined;
    function handleKey(event) {
      if (event.key === "Escape" && !saving) onClose();
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, saving, onClose]);

  if (!open) return null;

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (!form.category) {
      setError("Choose a category for this budget.");
      return;
    }
    if (!form.monthly_limit || Number(form.monthly_limit) <= 0) {
      setError("Enter a monthly limit greater than zero.");
      return;
    }
    if (!/^\d{4}-\d{2}$/.test(form.period)) {
      setError("Choose the budget month.");
      return;
    }

    const [year, month] = form.period.split("-").map(Number);
    const payload = {
      category: form.category,
      monthly_limit: form.monthly_limit,
      month,
      year,
    };

    setSaving(true);
    try {
      if (isEditing) {
        await updateBudget(initial.id, payload);
      } else {
        await createBudget(payload);
      }
      onSaved();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save the budget."));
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
        aria-labelledby="budget-modal-title"
        className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-white/10 bg-ink-900 p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
              {isEditing ? "Edit budget" : "New budget"}
            </p>
            <h2 id="budget-modal-title" className="mt-1 text-xl font-bold text-white">
              {isEditing ? "Update this limit" : "Set a category limit"}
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

          <div>
            <label
              htmlFor="budget-category"
              className="mb-1.5 block text-sm font-medium text-slate-300"
            >
              Category
            </label>
            <select
              id="budget-category"
              name="category"
              value={form.category}
              onChange={updateField}
              className="w-full rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 text-sm text-white outline-none transition focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
            >
              <option value="">Select a category</option>
              {(categories.expense_categories ?? []).map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField
              id="monthly_limit"
              name="monthly_limit"
              type="number"
              label="Monthly limit (INR)"
              min="0.01"
              step="0.01"
              inputMode="decimal"
              placeholder="0.00"
              value={form.monthly_limit}
              onChange={updateField}
              required
            />
            <div>
              <label
                htmlFor="budget-period"
                className="mb-1.5 block text-sm font-medium text-slate-300"
              >
                Month
              </label>
              <input
                id="budget-period"
                name="period"
                type="month"
                value={form.period}
                onChange={updateField}
                required
                className="w-full rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 text-sm text-white outline-none [color-scheme:dark] transition focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
              />
            </div>
          </div>

          <p className="text-xs leading-relaxed text-slate-500">
            Spending is calculated automatically from your expense transactions in this
            category for the selected month. You will be warned at 80% and 100%.
          </p>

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
              {saving ? "Saving…" : isEditing ? "Save changes" : "Create budget"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
