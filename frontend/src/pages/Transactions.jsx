import { useCallback, useEffect, useMemo, useState } from "react";

import ConfirmDialog from "../components/ConfirmDialog.jsx";
import ImportTransactionsModal from "../components/ImportTransactionsModal.jsx";
import TransactionFormModal from "../components/TransactionFormModal.jsx";
import { getApiErrorMessage } from "../services/api.js";
import {
  deleteTransaction,
  exportTransactionsCsv,
  fetchTransactionCategories,
  fetchTransactions,
} from "../services/transactions.js";
import { formatCurrency, formatDate } from "../utils/format.js";

const PAGE_SIZE = 10;
const EMPTY_FILTERS = { type: "", category: "", startDate: "", endDate: "" };

const inputClass =
  "w-full rounded-xl border border-white/10 bg-ink-850 px-3 py-2.5 text-sm text-slate-200 outline-none transition focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20";

export default function Transactions() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [page, setPage] = useState(0);
  const [data, setData] = useState({ items: [], total: 0 });
  const [categories, setCategories] = useState({
    expense_categories: [],
    income_categories: [],
  });
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState("");
  const [actionError, setActionError] = useState("");
  const [modal, setModal] = useState({ open: false, transaction: null });
  const [pendingDelete, setPendingDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => {
      setAppliedSearch(search.trim());
      setPage(0);
    }, 350);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    fetchTransactionCategories()
      .then(setCategories)
      .catch(() => setCategories({ expense_categories: [], income_categories: [] }));
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setListError("");

    const params = { limit: PAGE_SIZE, offset: page * PAGE_SIZE };
    if (filters.type) params.transaction_type = filters.type;
    if (filters.category) params.category = filters.category;
    if (filters.startDate) params.start_date = filters.startDate;
    if (filters.endDate) params.end_date = filters.endDate;
    if (appliedSearch) params.search = appliedSearch;

    try {
      setData(await fetchTransactions(params));
    } catch (err) {
      setListError(getApiErrorMessage(err, "Unable to load transactions."));
    } finally {
      setLoading(false);
    }
  }, [
    filters.type,
    filters.category,
    filters.startDate,
    filters.endDate,
    appliedSearch,
    page,
  ]);

  useEffect(() => {
    load();
  }, [load]);

  const categoryOptions = useMemo(() => {
    const expense = categories.expense_categories ?? [];
    const income = categories.income_categories ?? [];
    if (filters.type === "expense") return expense;
    if (filters.type === "income") return income;
    return Array.from(new Set([...expense, ...income])).sort();
  }, [categories, filters.type]);

  const total = data.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const rangeStart = total === 0 ? 0 : page * PAGE_SIZE + 1;
  const rangeEnd = Math.min(total, (page + 1) * PAGE_SIZE);
  const hasFilters = Boolean(
    search || filters.type || filters.category || filters.startDate || filters.endDate
  );

  function changeType(value) {
    const expense = categories.expense_categories ?? [];
    const income = categories.income_categories ?? [];
    const allowed =
      value === "expense" ? expense : value === "income" ? income : [...expense, ...income];

    setFilters((current) => ({
      ...current,
      type: value,
      category: allowed.includes(current.category) ? current.category : "",
    }));
    setPage(0);
  }

  function changeFilter(name, value) {
    setFilters((current) => ({ ...current, [name]: value }));
    setPage(0);
  }

  function clearFilters() {
    setFilters({ ...EMPTY_FILTERS });
    setSearch("");
    setAppliedSearch("");
    setPage(0);
  }

  function handleSaved() {
    setModal({ open: false, transaction: null });
    setActionError("");
    if (page === 0) {
      load();
    } else {
      setPage(0);
    }
  }

  function handleImported() {
    setActionError("");
    if (page === 0) {
      load();
    } else {
      setPage(0);
    }
  }

  async function handleExport() {
    setActionError("");
    setExporting(true);
    try {
      const params = {};
      if (filters.startDate) params.start_date = filters.startDate;
      if (filters.endDate) params.end_date = filters.endDate;
      const { blob, filename } = await exportTransactionsCsv(params);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Unable to export transactions."));
    } finally {
      setExporting(false);
    }
  }

  async function handleDelete() {
    if (!pendingDelete) return;
    setDeleting(true);
    setActionError("");
    try {
      await deleteTransaction(pendingDelete.id);
      setPendingDelete(null);
      if (data.items.length === 1 && page > 0) {
        setPage(page - 1);
      } else {
        load();
      }
    } catch (err) {
      setActionError(getApiErrorMessage(err, "Unable to delete the transaction."));
      setPendingDelete(null);
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
            Phase 4 · Transactions
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
            Income &amp; expenses
          </h1>
          <p className="mt-1.5 text-sm text-slate-400">
            Every record is private to your account. Categories are detected from the
            description and can be corrected anytime.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
          <button
            type="button"
            onClick={handleExport}
            disabled={exporting || total === 0}
            className="rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {exporting ? "Exporting…" : "Export CSV"}
          </button>
          <button
            type="button"
            onClick={() => setImportOpen(true)}
            className="rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:bg-white/10"
          >
            Import CSV
          </button>
          <button
            type="button"
            onClick={() => setModal({ open: true, transaction: null })}
            className="rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600"
          >
            + Add transaction
          </button>
        </div>
      </header>

      <section
        aria-label="Transaction filters"
        className="mt-6 rounded-2xl border border-white/10 bg-ink-900/60 p-4"
      >
        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-6">
          <div className="lg:col-span-2">
            <label htmlFor="search" className="sr-only">
              Search transactions
            </label>
            <input
              id="search"
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search description or category…"
              className={inputClass}
            />
          </div>

          <select
            aria-label="Filter by type"
            value={filters.type}
            onChange={(event) => changeType(event.target.value)}
            className={inputClass}
          >
            <option value="">All types</option>
            <option value="expense">Expenses</option>
            <option value="income">Income</option>
          </select>

          <select
            aria-label="Filter by category"
            value={filters.category}
            onChange={(event) => changeFilter("category", event.target.value)}
            className={inputClass}
          >
            <option value="">All categories</option>
            {categoryOptions.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>

          <input
            type="date"
            aria-label="Start date"
            value={filters.startDate}
            onChange={(event) => changeFilter("startDate", event.target.value)}
            className={inputClass}
          />
          <input
            type="date"
            aria-label="End date"
            value={filters.endDate}
            onChange={(event) => changeFilter("endDate", event.target.value)}
            className={inputClass}
          />
        </div>

        {hasFilters && (
          <div className="mt-3 flex justify-end">
            <button
              type="button"
              onClick={clearFilters}
              className="text-xs font-semibold text-slate-400 transition hover:text-white"
            >
              Clear filters
            </button>
          </div>
        )}
      </section>

      {actionError && (
        <p
          role="alert"
          className="mt-4 rounded-xl border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-sm text-rose-300"
        >
          {actionError}
        </p>
      )}

      <section className="mt-4 overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60">
        <div className="flex items-center justify-between border-b border-white/5 px-4 py-3">
          <h2 className="text-sm font-semibold text-white">Transactions</h2>
          <p className="text-xs text-slate-500">{total} matching</p>
        </div>

        {loading ? (
          <div className="space-y-3 p-4">
            {Array.from({ length: 5 }).map((_, index) => (
              <div key={index} className="h-16 animate-pulse rounded-xl bg-white/5" />
            ))}
          </div>
        ) : listError ? (
          <div role="alert" className="flex flex-col items-start gap-3 p-6 text-sm text-rose-300">
            <p>{listError}</p>
            <button
              type="button"
              onClick={load}
              className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-white/10"
            >
              Retry
            </button>
          </div>
        ) : data.items.length === 0 ? (
          <div className="flex flex-col items-center gap-3 px-6 py-16 text-center">
            <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-500/10 text-xl font-bold text-brand-300">
              ₹
            </span>
            <h3 className="text-base font-semibold text-white">No transactions found</h3>
            <p className="max-w-sm text-sm text-slate-400">
              {hasFilters
                ? "Try clearing the filters or add a new transaction."
                : "Add your first income or expense to start tracking your money."}
            </p>
            <button
              type="button"
              onClick={() => setModal({ open: true, transaction: null })}
              className="mt-1 rounded-xl bg-brand-500 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-600"
            >
              Add transaction
            </button>
          </div>
        ) : (
          <>
            <ul className="divide-y divide-white/5">
              {data.items.map((item) => {
                const isIncome = item.transaction_type === "income";
                return (
                  <li
                    key={item.id}
                    className="flex flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="flex min-w-0 items-start gap-3">
                      <span
                        className={
                          isIncome
                            ? "mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-mint-400/10 text-sm font-bold text-mint-400"
                            : "mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-rose-400/10 text-sm font-bold text-rose-400"
                        }
                      >
                        {isIncome ? "+" : "−"}
                      </span>
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-white">
                          {item.description || item.category}
                        </p>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                          <span>{formatDate(item.transaction_date)}</span>
                          <span className="h-1 w-1 rounded-full bg-slate-600" />
                          <span className="rounded bg-white/5 px-1.5 py-0.5 font-medium text-slate-400">
                            {item.category}
                          </span>
                          <span className={isIncome ? "text-mint-400" : "text-rose-400"}>
                            {isIncome ? "Income" : "Expense"}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center justify-between gap-3 pl-12 sm:justify-end sm:pl-0">
                      <span
                        className={
                          isIncome
                            ? "text-sm font-semibold text-mint-400"
                            : "text-sm font-semibold text-rose-400"
                        }
                      >
                        {isIncome ? "+" : "−"}
                        {formatCurrency(item.amount)}
                      </span>
                      <div className="flex gap-1">
                        <button
                          type="button"
                          onClick={() => setModal({ open: true, transaction: item })}
                          className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-300 transition hover:bg-brand-500/10"
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => setPendingDelete(item)}
                          className="rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-400 transition hover:bg-rose-400/10 hover:text-rose-300"
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ul>

            <div className="flex flex-col items-center justify-between gap-3 border-t border-white/5 px-4 py-3 sm:flex-row">
              <p className="text-xs text-slate-500">
                Showing {rangeStart}–{rangeEnd} of {total}
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPage((current) => Math.max(0, current - 1))}
                  disabled={page === 0}
                  className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-slate-200 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Previous
                </button>
                <span className="px-1 text-xs text-slate-400">
                  Page {page + 1} of {totalPages}
                </span>
                <button
                  type="button"
                  onClick={() =>
                    setPage((current) => (current + 1 < totalPages ? current + 1 : current))
                  }
                  disabled={page + 1 >= totalPages}
                  className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-semibold text-slate-200 transition hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      <TransactionFormModal
        open={modal.open}
        initial={modal.transaction}
        categories={categories}
        onClose={() => setModal({ open: false, transaction: null })}
        onSaved={handleSaved}
      />

      <ImportTransactionsModal
        open={importOpen}
        onClose={() => setImportOpen(false)}
        onImported={handleImported}
      />

      <ConfirmDialog
        open={Boolean(pendingDelete)}
        title="Delete this transaction?"
        message={
          pendingDelete
            ? `${pendingDelete.description || pendingDelete.category} · ${formatCurrency(
                pendingDelete.amount
              )}. This cannot be undone.`
            : ""
        }
        busy={deleting}
        onCancel={() => setPendingDelete(null)}
        onConfirm={handleDelete}
      />
    </div>
  );
}
