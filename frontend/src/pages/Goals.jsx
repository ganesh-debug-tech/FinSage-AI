import { useCallback, useEffect, useState } from "react";

import ConfirmDialog from "../components/ConfirmDialog.jsx";
import SavingsGoalFormModal from "../components/SavingsGoalFormModal.jsx";
import { getApiErrorMessage } from "../services/api.js";
import { deleteGoal, fetchGoals } from "../services/goals.js";
import { formatCurrency, formatDate } from "../utils/format.js";

const STATUS = {
  active: {
    label: "In progress",
    badge: "border-brand-500/30 bg-brand-500/10 text-brand-300",
    bar: "bg-brand-500",
  },
  completed: {
    label: "Completed",
    badge: "border-mint-400/30 bg-mint-400/10 text-mint-400",
    bar: "bg-mint-400",
  },
  overdue: {
    label: "Overdue",
    badge: "border-rose-400/30 bg-rose-400/10 text-rose-300",
    bar: "bg-rose-400",
  },
};

const EMPTY_DATA = {
  items: [],
  total_target: 0,
  total_saved: 0,
  overall_progress_percentage: 0,
};

function timeline(goal) {
  if (goal.status === "completed") return "Goal reached";
  if (goal.status === "overdue") {
    return `${Math.abs(goal.days_remaining)} days overdue`;
  }
  return `${goal.days_remaining} days left`;
}

export default function Goals() {
  const [data, setData] = useState(EMPTY_DATA);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [modal, setModal] = useState({ open: false, goal: null });
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setData(await fetchGoals());
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load savings goals."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  function handleSaved() {
    setModal({ open: false, goal: null });
    setActionError("");
    load();
  }

  async function handleDelete() {
    if (!pendingDelete) return;
    setDeleting(true);
    setActionError("");
    try {
      await deleteGoal(pendingDelete.id);
      setPendingDelete(null);
      load();
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Unable to delete the savings goal."));
      setPendingDelete(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
            Phase 6 · Savings goals
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
            Savings goals
          </h1>
          <p className="mt-1.5 text-sm text-slate-400">
            Track progress towards what matters and see the monthly amount needed.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setModal({ open: true, goal: null })}
          className="self-start rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600 sm:self-auto"
        >
          + New goal
        </button>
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
          <section aria-label="Savings totals" className="mt-6 grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                Total saved
              </p>
              <p className="mt-2 text-2xl font-bold tracking-tight text-mint-400">
                {formatCurrency(data.total_saved)}
              </p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                Total target
              </p>
              <p className="mt-2 text-2xl font-bold tracking-tight text-white">
                {formatCurrency(data.total_target)}
              </p>
            </div>
            <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                Overall progress
              </p>
              <p className="mt-2 text-2xl font-bold tracking-tight text-brand-300">
                {data.overall_progress_percentage.toFixed(1)}%
              </p>
              <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/5">
                <div
                  className="h-full rounded-full bg-brand-500"
                  style={{
                    width: `${Math.min(100, data.overall_progress_percentage)}%`,
                  }}
                />
              </div>
            </div>
          </section>

          {actionError && (
            <p
              role="alert"
              className="mt-4 rounded-xl border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-sm text-rose-300"
            >
              {actionError}
            </p>
          )}

          {loading ? (
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              {Array.from({ length: 2 }).map((_, index) => (
                <div key={index} className="h-56 animate-pulse rounded-2xl bg-white/5" />
              ))}
            </div>
          ) : data.items.length === 0 ? (
            <div className="mt-4 flex flex-col items-center gap-3 rounded-2xl border border-white/10 bg-ink-900/60 px-6 py-16 text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-mint-400/10 text-xl font-bold text-mint-400">
                ₹
              </span>
              <h2 className="text-base font-semibold text-white">No savings goals yet</h2>
              <p className="max-w-sm text-sm text-slate-400">
                Create a goal such as an emergency fund, travel or a new laptop and track
                your progress here.
              </p>
              <button
                type="button"
                onClick={() => setModal({ open: true, goal: null })}
                className="mt-1 rounded-xl bg-brand-500 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-600"
              >
                Create your first goal
              </button>
            </div>
          ) : (
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              {data.items.map((goal) => {
                const meta = STATUS[goal.status] ?? STATUS.active;
                return (
                  <article
                    key={goal.id}
                    className="flex flex-col rounded-2xl border border-white/10 bg-ink-900/60 p-5"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <h2 className="truncate text-base font-semibold text-white">
                          {goal.goal_name}
                        </h2>
                        <p className="mt-0.5 text-xs text-slate-500">
                          Target {formatDate(goal.target_date)} · {timeline(goal)}
                        </p>
                      </div>
                      <span
                        className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${meta.badge}`}
                      >
                        {meta.label}
                      </span>
                    </div>

                    <div className="mt-4 flex items-baseline justify-between">
                      <p className="text-lg font-bold text-white">
                        {formatCurrency(goal.current_amount)}
                      </p>
                      <p className="text-xs text-slate-500">
                        of {formatCurrency(goal.target_amount)}
                      </p>
                    </div>

                    <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-white/5">
                      <div
                        className={`h-full rounded-full ${meta.bar}`}
                        style={{ width: `${Math.min(100, goal.progress_percentage)}%` }}
                      />
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-xs text-slate-500">
                      <span>{goal.progress_percentage.toFixed(1)}% complete</span>
                      <span>
                        {goal.status === "completed"
                          ? "Fully funded"
                          : `${formatCurrency(goal.remaining_amount)} to go`}
                      </span>
                    </div>

                    {goal.status === "active" && (
                      <p className="mt-3 rounded-xl bg-white/5 px-3 py-2 text-xs text-slate-300">
                        Save{" "}
                        <span className="font-semibold text-brand-300">
                          {formatCurrency(goal.suggested_monthly_savings)}
                        </span>{" "}
                        per month to reach this on time.
                      </p>
                    )}
                    {goal.status === "overdue" && (
                      <p className="mt-3 rounded-xl bg-rose-400/5 px-3 py-2 text-xs text-rose-300">
                        Needed {formatCurrency(goal.remaining_amount)} to catch up.
                      </p>
                    )}

                    <div className="mt-auto flex justify-end gap-1 pt-3">
                      <button
                        type="button"
                        onClick={() => setModal({ open: true, goal })}
                        className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-300 transition hover:bg-brand-500/10"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => setPendingDelete(goal)}
                        className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-400 transition hover:bg-rose-400/10 hover:text-rose-300"
                      >
                        Delete
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </>
      )}

      <SavingsGoalFormModal
        open={modal.open}
        initial={modal.goal}
        onClose={() => setModal({ open: false, goal: null })}
        onSaved={handleSaved}
      />

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete this savings goal?"
        message={
          pendingDelete
            ? `${pendingDelete.goal_name} · ${formatCurrency(pendingDelete.target_amount)} target. This cannot be undone.`
            : ""
        }
        busy={deleting}
        onCancel={() => setPendingDelete(null)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
