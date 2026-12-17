import { useCallback, useEffect, useState } from "react";

import BudgetFormModal from "../components/BudgetFormModal.jsx";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import { getApiErrorMessage } from "../services/api.js";
import {
  createBudget,
  deleteBudget,
  fetchBudgetSuggestions,
  fetchBudgets,
} from "../services/budgets.js";
import { fetchTransactionCategories } from "../services/transactions.js";
import { formatCurrency } from "../utils/format.js";

const STATUS = {
  ok: {
    label: "On track",
    badge: "border-mint-400/30 bg-mint-400/10 text-mint-400",
    bar: "bg-mint-400",
  },
  warning: {
    label: "Near limit",
    badge: "border-amber-400/30 bg-amber-400/10 text-amber-400",
    bar: "bg-amber-400",
  },
  exceeded: {
    label: "Over budget",
    badge: "border-rose-400/30 bg-rose-400/10 text-rose-300",
    bar: "bg-rose-400",
  },
};

const EMPTY_DATA = {
  items: [],
  total_limit: 0,
  total_spent: 0,
  total_remaining: 0,
  overall_percentage_used: 0,
};

function currentPeriod() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
}

function periodLabel(period) {
  if (!/^\d{4}-\d{2}$/.test(period)) return "This month";
  const [year, month] = period.split("-").map(Number);
  return new Date(year, month - 1, 1).toLocaleDateString("en-IN", {
    month: "long",
    year: "numeric",
  });
}

export default function Budgets() {
  const [period, setPeriod] = useState(currentPeriod);
  const [data, setData] = useState(EMPTY_DATA);
  const [categories, setCategories] = useState({
    expense_categories: [],
    income_categories: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [modal, setModal] = useState({ open: false, budget: null });
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [suggestions, setSuggestions] = useState({
    open: false,
    loading: false,
    items: [],
    error: "",
  });
  const [addingCategory, setAddingCategory] = useState("");

  useEffect(() => {
    fetchTransactionCategories()
      .then(setCategories)
      .catch(() => setCategories({ expense_categories: [], income_categories: [] }));
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    const [year, month] = period
      ? [Number(period.slice(0, 4)), Number(period.slice(5, 7))]
      : [undefined, undefined];

    try {
      setData(await fetchBudgets(year && month ? { year, month } : {}));
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load budgets."));
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    load();
  }, [load]);

  function handleSaved() {
    setModal({ open: false, budget: null });
    setActionError("");
    load();
  }

  async function handleDelete() {
    if (!pendingDelete) return;
    setDeleting(true);
    setActionError("");
    try {
      await deleteBudget(pendingDelete.id);
      setPendingDelete(null);
      load();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Unable to delete the budget."));
      setPendingDelete(null);
    } finally {
      setDeleting(false);
    }
  }

  async function toggleSuggestions() {
    if (suggestions.open) {
      setSuggestions({ open: false, loading: false, items: [], error: "" });
      return;
    }
    setSuggestions({ open: true, loading: true, items: [], error: "" });
    try {
      const result = await fetchBudgetSuggestions(3);
      setSuggestions({
        open: true,
        loading: false,
        items: result.items ?? [],
        error: "",
      });
    } catch (err) {
      setSuggestions({
        open: true,
        loading: false,
        items: [],
        error: getApiErrorMessage(err, "Unable to load suggestions."),
      });
    }
  }

  async function applySuggestion(item) {
    const [year, month] = period.split("-").map(Number);
    if (!year || !month) return;
    setAddingCategory(item.category);
    setActionError("");
    try {
      await createBudget({
        category: item.category,
        monthly_limit: item.recommended_limit,
        month,
        year,
      });
      setSuggestions((current) => ({
        ...current,
        items: current.items.filter((entry) => entry.category !== item.category),
      }));
      load();
    } catch (err) {
      setActionError(
        getApiErrorMessage(err, "Unable to create the suggested budget.")
      );
    } finally {
      setAddingCategory("");
    }
  }

  const overBudget = data.total_remaining < 0;
  const budgetedCategories = new Set(data.items.map((budget) => budget.category));

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
            Phase 6 · Budgets
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
            Monthly budgets
          </h1>
          <p className="mt-1.5 text-sm text-slate-400">
            {periodLabel(period)} · limits are compared with your recorded expenses.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="month"
            value={period}
            onChange={(event) => setPeriod(event.target.value)}
            aria-label="Budget month"
            className="rounded-xl border border-white/10 bg-ink-850 px-3 py-2.5 text-sm text-slate-200 outline-none [color-scheme:dark] focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
          />
          <button
            type="button"
            onClick={toggleSuggestions}
            className="rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:bg-white/10"
          >
            {suggestions.open ? "Hide suggestions" : "Suggest limits"}
          </button>
          <button
            type="button"
            onClick={() => setModal({ open: true, budget: null })}
            className="rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600"
          >
            + New budget
          </button>
        </div>
      </header>

      {error ? (
        <div
          role="alert"
          className="mt-8 flex flex-col items-start gap-3 rounded-2xl border border-rose-400/20 bg-rose-400/5 p-6 text-sm text-rose-300"
        >
          <p>{error}</p>
          <button
            type="button"
            onClick={load}
            className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-white/10"
          >
            Retry
          </button>
        </div>
      ) : (
        <>
          <section aria-label="Budget totals" className="mt-6 grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                Total limit
              </p>
              <p className="mt-2 text-2xl font-bold tracking-tight text-white">
                {formatCurrency(data.total_limit)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {data.items.length} {data.items.length === 1 ? "category" : "categories"}
              </p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                Spent
              </p>
              <p className="mt-2 text-2xl font-bold tracking-tight text-rose-400">
                {formatCurrency(data.total_spent)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {data.overall_percentage_used.toFixed(1)}% of total limit
              </p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                {overBudget ? "Over budget" : "Remaining"}
              </p>
              <p
                className={`mt-2 text-2xl font-bold tracking-tight ${
                  overBudget ? "text-rose-400" : "text-mint-400"
                }`}
              >
                {formatCurrency(Math.abs(data.total_remaining))}
              </p>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/5">
                <div
                  className={`h-full rounded-full ${
                    overBudget ? "bg-rose-400" : "bg-brand-500"
                  }`}
                  style={{ width: `${Math.min(100, data.overall_percentage_used)}%` }}
                />
              </div>
            </div>
          </section>

          {suggestions.open && (
            <section
              aria-label="Suggested budgets"
              className="mt-4 rounded-2xl border border-brand-500/20 bg-brand-500/5 p-5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-white">
                    Suggested limits
                  </h2>
                  <p className="mt-1 text-xs text-slate-400">
                    Based on your average spending over the last 3 months, plus a 5%
                    buffer.
                  </p>
                </div>
              </div>

              {suggestions.loading ? (
                <div className="mt-4 space-y-2">
                  {Array.from({ length: 3 }).map((_, index) => (
                    <div
                      key={index}
                      className="h-12 animate-pulse rounded-xl bg-white/5"
                    />
                  ))}
                </div>
              ) : suggestions.error ? (
                <p className="mt-4 text-sm text-rose-300">{suggestions.error}</p>
              ) : suggestions.items.length === 0 ? (
                <p className="mt-4 text-sm text-slate-400">
                  No recent spending found. Add a few expenses to get suggestions.
                </p>
              ) : (
                <ul className="mt-4 divide-y divide-white/5">
                  {suggestions.items.map((item) => {
                    const alreadyBudgeted = budgetedCategories.has(item.category);
                    return (
                      <li
                        key={item.category}
                        className="flex flex-wrap items-center justify-between gap-3 py-3"
                      >
                        <div>
                          <p className="text-sm font-semibold text-white">
                            {item.category}
                          </p>
                          <p className="mt-0.5 text-xs text-slate-400">
                            Avg {formatCurrency(item.average_monthly_spend)} · suggest{" "}
                            <span className="font-semibold text-brand-300">
                              {formatCurrency(item.recommended_limit)}
                            </span>
                          </p>
                        </div>
                        {alreadyBudgeted ? (
                          <span className="rounded-full border border-mint-400/30 bg-mint-400/10 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-mint-400">
                            Budgeted
                          </span>
                        ) : (
                          <button
                            type="button"
                            onClick={() => applySuggestion(item)}
                            disabled={addingCategory === item.category}
                            className="rounded-lg bg-brand-500 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-60"
                          >
                            {addingCategory === item.category ? "Adding…" : "Add budget"}
                          </button>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </section>
          )}

          {actionError && (
            <p
              role="alert"
              className="mt-4 rounded-xl border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-sm text-rose-300"
            >
              {actionError}
            </p>
          )}

          <section className="mt-4 overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60">
            <div className="flex items-center justify-between border-b border-white/5 px-5 py-3">
              <h2 className="text-sm font-semibold text-white">Category limits</h2>
              <p className="text-xs text-slate-500">
                Alerts at 80% and 100% of each limit
              </p>
            </div>

            {loading ? (
              <div className="space-y-3 p-4">
                {Array.from({ length: 3 }).map((_, index) => (
                  <div key={index} className="h-24 animate-pulse rounded-xl bg-white/5" />
                ))}
              </div>
            ) : data.items.length === 0 ? (
              <div className="flex flex-col items-center gap-3 px-6 py-16 text-center">
                <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-500/10 text-xl font-bold text-brand-300">
                  ₹
                </span>
                <h3 className="text-base font-semibold text-white">No budgets yet</h3>
                <p className="max-w-sm text-sm text-slate-400">
                  Set a monthly limit for a category to track how much you have left.
                </p>
                <button
                  type="button"
                  onClick={() => setModal({ open: true, budget: null })}
                  className="mt-1 rounded-xl bg-brand-500 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-600"
                >
                  Create your first budget
                </button>
              </div>
            ) : (
              <ul className="divide-y divide-white/5">
                {data.items.map((budget) => {
                  const meta = STATUS[budget.status] ?? STATUS.ok;
                  const over = budget.remaining < 0;
                  return (
                    <li key={budget.id} className="px-5 py-4">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <h3 className="text-sm font-semibold text-white">
                              {budget.category}
                            </h3>
                            <span
                              className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${meta.badge}`}
                            >
                              {meta.label}
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-slate-500">
                            {formatCurrency(budget.spent)} spent of{" "}
                            {formatCurrency(budget.monthly_limit)}
                          </p>
                        </div>
                        <div className="flex gap-1">
                          <button
                            type="button"
                            onClick={() => setModal({ open: true, budget })}
                            className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-300 transition hover:bg-brand-500/10"
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => setPendingDelete(budget)}
                            className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-400 transition hover:bg-rose-400/10 hover:text-rose-300"
                          >
                            Delete
                          </button>
                        </div>
                      </div>

                      <div className="mt-3 flex items-center justify-between text-xs">
                        <span className={over ? "text-rose-400" : "text-slate-400"}>
                          {over
                            ? `Over by ${formatCurrency(Math.abs(budget.remaining))}`
                            : `${formatCurrency(budget.remaining)} left`}
                        </span>
                        <span className="font-medium text-slate-400">
                          {budget.percentage_used.toFixed(1)}%
                        </span>
                      </div>
                      <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-white/5">
                        <div
                          className={`h-full rounded-full ${meta.bar}`}
                          style={{
                            width: `${Math.min(100, budget.percentage_used)}%`,
                          }}
                        />
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        </>
      )}

      <BudgetFormModal
        open={modal.open}
        initial={modal.budget}
        categories={categories}
        defaultPeriod={period || currentPeriod()}
        onClose={() => setModal({ open: false, budget: null })}
        onSaved={handleSaved}
      />

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete this budget?"
        message={
          pendingDelete
            ? `${pendingDelete.category} · ${formatCurrency(pendingDelete.monthly_limit)} limit. This cannot be undone.`
            : ""
        }
        busy={deleting}
        onCancel={() => setPendingDelete(null)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
