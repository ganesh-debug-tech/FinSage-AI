import { useEffect, useState } from "react";

import { getApiErrorMessage } from "../services/api.js";
import { createGoal, updateGoal } from "../services/goals.js";
import FormField from "./FormField.jsx";

function defaultTargetDate() {
  const date = new Date();
  date.setMonth(date.getMonth() + 6);
  return date.toISOString().slice(0, 10);
}

const emptyForm = {
  goal_name: "",
  target_amount: "",
  current_amount: "0",
  target_date: defaultTargetDate(),
};

export default function SavingsGoalFormModal({ open, initial, onClose, onSaved }) {
  const [form, setForm] = useState(emptyForm);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const isEditing = Boolean(initial);

  useEffect(() => {
    if (!open) return;
    setForm(
      initial
        ? {
            goal_name: initial.goal_name,
            target_amount: String(initial.target_amount),
            current_amount: String(initial.current_amount),
            target_date: initial.target_date,
          }
        : emptyForm
    );
    setError("");
    setSaving(false);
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

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (!form.goal_name.trim()) {
      setError("Give your goal a name.");
      return;
    }
    if (!form.target_amount || Number(form.target_amount) <= 0) {
      setError("Enter a target amount greater than zero.");
      return;
    }
    if (form.current_amount !== "" && Number(form.current_amount) < 0) {
      setError("Saved amount cannot be negative.");
      return;
    }
    if (!form.target_date) {
      setError("Choose a target date.");
      return;
    }

    const payload = {
      goal_name: form.goal_name.trim(),
      target_amount: form.target_amount,
      current_amount: form.current_amount === "" ? "0" : form.current_amount,
      target_date: form.target_date,
    };

    setSaving(true);
    try {
      if (isEditing) {
        await updateGoal(initial.id, payload);
      } else {
        await createGoal(payload);
      }
      onSaved();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to save the savings goal."));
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
        aria-labelledby="goal-modal-title"
        className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-white/10 bg-ink-900 p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
              {isEditing ? "Edit goal" : "New goal"}
            </p>
            <h2 id="goal-modal-title" className="mt-1 text-xl font-bold text-white">
              {isEditing ? "Update your progress" : "Plan a savings goal"}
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

          <FormField
            id="goal_name"
            name="goal_name"
            type="text"
            label="Goal name"
            maxLength={100}
            placeholder="e.g. Emergency fund"
            value={form.goal_name}
            onChange={updateField}
            required
          />

          <div className="grid gap-4 sm:grid-cols-2">
            <FormField
              id="target_amount"
              name="target_amount"
              type="number"
              label="Target amount (INR)"
              min="0.01"
              step="0.01"
              inputMode="decimal"
              placeholder="0.00"
              value={form.target_amount}
              onChange={updateField}
              required
            />
            <FormField
              id="current_amount"
              name="current_amount"
              type="number"
              label="Saved so far (INR)"
              min="0"
              step="0.01"
              inputMode="decimal"
              placeholder="0.00"
              value={form.current_amount}
              onChange={updateField}
            />
          </div>

          <FormField
            id="target_date"
            name="target_date"
            type="date"
            label="Target date"
            value={form.target_date}
            onChange={updateField}
            required
          />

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
              {saving ? "Saving…" : isEditing ? "Save changes" : "Create goal"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
