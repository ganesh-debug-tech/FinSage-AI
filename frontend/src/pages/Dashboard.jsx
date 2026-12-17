import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { getApiErrorMessage } from "../services/api.js";
import { fetchDashboardCharts, fetchDashboardSummary } from "../services/dashboard.js";
import {
  fetchAnomalies,
  fetchExpenseForecast,
  fetchFinancialHealth,
  fetchSubscriptions,
} from "../services/insights.js";
import { fetchTransactions } from "../services/transactions.js";
import { formatCurrency, formatDate } from "../utils/format.js";

const PALETTE = [
  "#60a5fa",
  "#34d399",
  "#fbbf24",
  "#fb7185",
  "#a78bfa",
  "#22d3ee",
  "#f472b6",
  "#4ade80",
  "#f97316",
  "#94a3b8",
];

const compactFormatter = new Intl.NumberFormat("en-IN", {
  notation: "compact",
  maximumFractionDigits: 1,
});

function compactCurrency(value) {
  return `₹${compactFormatter.format(Number(value) || 0)}`;
}

function currentPeriod() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
}

function ChangeIndicator({ change, invert = false }) {
  if (!change || change.percentage === null) {
    return <p className="mt-2 text-xs text-slate-500">No prior month data</p>;
  }
  const rising = change.percentage >= 0;
  const good = invert ? !rising : rising;
  return (
    <p
      className={`mt-2 flex flex-wrap items-center gap-1 text-xs font-medium ${
        good ? "text-mint-400" : "text-rose-400"
      }`}
    >
      <span>{rising ? "▲" : "▼"}</span>
      <span>{Math.abs(change.percentage).toFixed(1)}%</span>
      <span className="font-normal text-slate-500">vs last month</span>
    </p>
  );
}

function KpiCard({ label, value, hint, accent, children }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
      <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
        {label}
      </p>
      <p className={`mt-2 text-2xl font-bold tracking-tight ${accent}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
      {children}
    </div>
  );
}

function TrendTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-xl border border-white/10 bg-ink-900/95 px-3 py-2 text-xs shadow-2xl">
      <p className="mb-1 font-semibold text-white">{label}</p>
      {payload.map((entry) => (
        <p key={entry.dataKey} style={{ color: entry.color }}>
          {entry.name}: {formatCurrency(entry.value)}
        </p>
      ))}
    </div>
  );
}

function CategoryTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-xl border border-white/10 bg-ink-900/95 px-3 py-2 text-xs shadow-2xl">
      <p className="font-semibold text-white">{item.category}</p>
      <p className="text-slate-300">{formatCurrency(item.amount)}</p>
      <p className="text-slate-500">{item.percentage.toFixed(1)}% of expenses</p>
    </div>
  );
}

export default function Dashboard() {
  const [period, setPeriod] = useState(currentPeriod);
  const [summary, setSummary] = useState(null);
  const [charts, setCharts] = useState(null);
  const [recent, setRecent] = useState([]);
  const [insights, setInsights] = useState({
    health: null,
    forecast: null,
    anomalies: null,
    subscriptions: null,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");

    const [year, month] = period
      ? [Number(period.slice(0, 4)), Number(period.slice(5, 7))]
      : [undefined, undefined];
    const params = year && month ? { year, month } : {};

    try {
      const [summaryData, chartData, recentData] = await Promise.all([
        fetchDashboardSummary(params),
        fetchDashboardCharts(params),
        fetchTransactions({ limit: 5 }),
      ]);
      setSummary(summaryData);
      setCharts(chartData);
      setRecent(recentData.items ?? []);

      const [health, forecast, anomalies, subscriptions] = await Promise.allSettled([
        fetchFinancialHealth(params),
        fetchExpenseForecast(params),
        fetchAnomalies(params),
        fetchSubscriptions(),
      ]);
      setInsights({
        health: health.status === "fulfilled" ? health.value : null,
        forecast: forecast.status === "fulfilled" ? forecast.value : null,
        anomalies: anomalies.status === "fulfilled" ? anomalies.value : null,
        subscriptions:
          subscriptions.status === "fulfilled" ? subscriptions.value : null,
      });
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load your dashboard."));
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    load();
  }, [load]);

  const monthLabel = summary
    ? new Date(summary.year, summary.month - 1, 1).toLocaleDateString("en-IN", {
        month: "long",
        year: "numeric",
      })
    : "This month";

  const categories = charts?.category_breakdown ?? [];
  const isEmpty = summary?.transaction_count === 0;

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
            Phase 5 · Dashboard
          </p>
          <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
            Financial overview
          </h1>
          <p className="mt-1.5 text-sm text-slate-400">
            {monthLabel} · every figure is computed from your own records.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="month"
            value={period}
            onChange={(event) => setPeriod(event.target.value)}
            aria-label="Dashboard month"
            className="rounded-xl border border-white/10 bg-ink-850 px-3 py-2.5 text-sm text-slate-200 outline-none [color-scheme:dark] focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
          />
          <Link
            to="/transactions"
            className="rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600"
          >
            Manage transactions
          </Link>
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
      ) : loading || !summary ? (
        <div className="mt-8 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {Array.from({ length: 4 }).map((_, index) => (
              <div key={index} className="h-32 animate-pulse rounded-2xl bg-white/5" />
            ))}
          </div>
          <div className="grid gap-4 lg:grid-cols-[1.6fr_1fr]">
            <div className="h-80 animate-pulse rounded-2xl bg-white/5" />
            <div className="h-80 animate-pulse rounded-2xl bg-white/5" />
          </div>
        </div>
      ) : (
        <>
          {isEmpty && (
            <div className="mt-6 flex flex-col gap-3 rounded-2xl border border-brand-500/20 bg-brand-500/5 p-5 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-sm font-semibold text-white">
                  No activity in {monthLabel}
                </h2>
                <p className="mt-1 text-sm text-slate-400">
                  Add an income or expense to bring this dashboard to life.
                </p>
              </div>
              <Link
                to="/transactions"
                className="self-start rounded-xl bg-brand-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-600 sm:self-auto"
              >
                Add transaction
              </Link>
            </div>
          )}

          <section aria-label="Key figures" className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <KpiCard
              label="Income"
              value={formatCurrency(summary.total_income)}
              accent="text-mint-400"
              hint={`${summary.transaction_count} transaction${summary.transaction_count === 1 ? "" : "s"} this month`}
            >
              <ChangeIndicator change={summary.income_change} />
            </KpiCard>

            <KpiCard
              label="Expenses"
              value={formatCurrency(summary.total_expenses)}
              accent="text-rose-400"
            >
              <ChangeIndicator change={summary.expense_change} invert />
            </KpiCard>

            <KpiCard
              label="Net savings"
              value={formatCurrency(summary.net_savings)}
              accent={summary.net_savings >= 0 ? "text-mint-400" : "text-rose-400"}
              hint="Income minus expenses"
            >
              <p className="mt-2 text-xs text-slate-500">
                Last month: {formatCurrency(summary.previous_month.net_savings)}
              </p>
            </KpiCard>

            <KpiCard
              label="Savings rate"
              value={`${summary.savings_rate.toFixed(1)}%`}
              accent="text-amber-400"
              hint="Share of income kept"
            >
              {summary.top_expense_category ? (
                <p className="mt-2 truncate text-xs text-slate-500">
                  Top spend: {summary.top_expense_category.category} ·{" "}
                  {formatCurrency(summary.top_expense_category.amount)}
                </p>
              ) : (
                <p className="mt-2 text-xs text-slate-500">No expenses this month</p>
              )}
            </KpiCard>
          </section>

          {(insights.health ||
            insights.forecast ||
            insights.anomalies ||
            insights.subscriptions) && (
            <section
              aria-label="AI insights"
              className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
            >
              {insights.health && (
                <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                    Financial health
                  </p>
                  <p className="mt-2 flex items-baseline gap-1.5">
                    <span
                      className={`text-3xl font-bold tracking-tight ${
                        insights.health.score >= 80
                          ? "text-mint-400"
                          : insights.health.score >= 60
                          ? "text-amber-400"
                          : "text-rose-400"
                      }`}
                    >
                      {Math.round(insights.health.score)}
                    </span>
                    <span className="text-xs text-slate-500">/ 100</span>
                  </p>
                  <p className="mt-1 text-xs font-semibold text-slate-300">
                    {insights.health.grade}
                  </p>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/5">
                    <div
                      className={`h-full rounded-full ${
                        insights.health.score >= 80
                          ? "bg-mint-400"
                          : insights.health.score >= 60
                          ? "bg-amber-400"
                          : "bg-rose-400"
                      }`}
                      style={{ width: `${Math.min(100, insights.health.score)}%` }}
                    />
                  </div>
                  <p className="mt-2 line-clamp-2 text-xs text-slate-500">
                    {insights.health.summary}
                  </p>
                </div>
              )}

              {insights.forecast && (
                <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                    Month-end forecast
                  </p>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-white">
                    {formatCurrency(insights.forecast.projected_expenses)}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">Projected expenses</p>
                  <p
                    className={`mt-2 text-xs font-medium ${
                      insights.forecast.projected_net_savings >= 0
                        ? "text-mint-400"
                        : "text-rose-400"
                    }`}
                  >
                    Net savings: {formatCurrency(insights.forecast.projected_net_savings)}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-600">
                    Blend of recent trend and average
                  </p>
                </div>
              )}

              {insights.anomalies && (
                <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                    Unusual spending
                  </p>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-amber-400">
                    {insights.anomalies.items.length}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {insights.anomalies.items.length === 1
                      ? "flagged transaction"
                      : "flagged transactions"}
                  </p>
                  {insights.anomalies.items.length > 0 ? (
                    <ul className="mt-2 space-y-1 text-xs text-slate-400">
                      {insights.anomalies.items.slice(0, 2).map((item) => (
                        <li key={item.transaction_id} className="truncate">
                          {item.description || item.category} ·{" "}
                          <span className="text-slate-300">
                            {formatCurrency(item.amount)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-2 text-xs text-slate-600">
                      Nothing unusual this month.
                    </p>
                  )}
                </div>
              )}

              {insights.subscriptions && (
                <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                    Recurring payments
                  </p>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-white">
                    {formatCurrency(insights.subscriptions.monthly_total)}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">per month</p>
                  {insights.subscriptions.items.length > 0 ? (
                    <ul className="mt-2 space-y-1 text-xs text-slate-400">
                      {insights.subscriptions.items.slice(0, 2).map((item) => (
                        <li key={item.description} className="truncate">
                          {item.description} ·{" "}
                          <span className="text-slate-300">
                            {formatCurrency(item.monthly_cost)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-2 text-xs text-slate-600">
                      No recurring payments detected.
                    </p>
                  )}
                </div>
              )}
            </section>
          )}

          <div className="mt-4 grid gap-4 lg:grid-cols-[1.6fr_1fr]">
            <section
              aria-label="Monthly income and expenses"
              className="rounded-2xl border border-white/10 bg-ink-900/60 p-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-white">Last 6 months</h2>
                <div className="flex items-center gap-4 text-xs text-slate-400">
                  <span className="flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-full bg-mint-400" /> Income
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="h-2 w-2 rounded-full bg-rose-400" /> Expenses
                  </span>
                </div>
              </div>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={charts?.monthly_trend ?? []}
                    margin={{ top: 8, right: 8, left: 0, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="incomeFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#34d399" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="expenseFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#fb7185" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#fb7185" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid
                      strokeDasharray="3 3"
                      stroke="rgba(148,163,184,0.12)"
                      vertical={false}
                    />
                    <XAxis
                      dataKey="label"
                      tickLine={false}
                      axisLine={false}
                      tick={{ fill: "#64748b", fontSize: 11 }}
                    />
                    <YAxis
                      tickLine={false}
                      axisLine={false}
                      width={62}
                      tick={{ fill: "#64748b", fontSize: 11 }}
                      tickFormatter={compactCurrency}
                    />
                    <Tooltip
                      content={<TrendTooltip />}
                      cursor={{ stroke: "rgba(148,163,184,0.25)" }}
                    />
                    <Area
                      type="monotone"
                      dataKey="total_income"
                      name="Income"
                      stroke="#34d399"
                      strokeWidth={2}
                      fill="url(#incomeFill)"
                    />
                    <Area
                      type="monotone"
                      dataKey="total_expenses"
                      name="Expenses"
                      stroke="#fb7185"
                      strokeWidth={2}
                      fill="url(#expenseFill)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section
              aria-label="Expense categories"
              className="rounded-2xl border border-white/10 bg-ink-900/60 p-5"
            >
              <h2 className="text-sm font-semibold text-white">Where the money went</h2>
              {categories.length === 0 ? (
                <div className="flex h-64 flex-col items-center justify-center gap-2 text-center">
                  <p className="text-sm font-medium text-slate-300">No expenses yet</p>
                  <p className="max-w-[14rem] text-xs text-slate-500">
                    Category totals appear here once you record an expense.
                  </p>
                </div>
              ) : (
                <>
                  <div className="relative mt-2 h-48 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={categories}
                          dataKey="amount"
                          nameKey="category"
                          innerRadius={52}
                          outerRadius={82}
                          paddingAngle={3}
                          stroke="none"
                        >
                          {categories.map((entry, index) => (
                            <Cell
                              key={entry.category}
                              fill={PALETTE[index % PALETTE.length]}
                            />
                          ))}
                        </Pie>
                        <Tooltip content={<CategoryTooltip />} />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                      <p className="text-[10px] uppercase tracking-wider text-slate-500">
                        Total
                      </p>
                      <p className="text-sm font-bold text-white">
                        {formatCurrency(charts?.total_expenses ?? 0)}
                      </p>
                    </div>
                  </div>
                  <ul className="mt-2 space-y-2">
                    {categories.slice(0, 5).map((item, index) => (
                      <li key={item.category} className="flex items-center gap-2 text-xs">
                        <span
                          className="h-2 w-2 shrink-0 rounded-full"
                          style={{ backgroundColor: PALETTE[index % PALETTE.length] }}
                        />
                        <span className="min-w-0 flex-1 truncate text-slate-300">
                          {item.category}
                        </span>
                        <span className="text-slate-500">{item.percentage.toFixed(1)}%</span>
                        <span className="w-20 text-right font-medium text-slate-300">
                          {formatCurrency(item.amount)}
                        </span>
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>
          </div>

          <section
            aria-label="Recent transactions"
            className="mt-4 rounded-2xl border border-white/10 bg-ink-900/60"
          >
            <div className="flex items-center justify-between border-b border-white/5 px-5 py-3">
              <h2 className="text-sm font-semibold text-white">Recent transactions</h2>
              <Link
                to="/transactions"
                className="text-xs font-semibold text-brand-300 transition hover:text-white"
              >
                View all →
              </Link>
            </div>
            {recent.length === 0 ? (
              <div className="px-5 py-8 text-center text-sm text-slate-400">
                No transactions yet.{" "}
                <Link to="/transactions" className="font-semibold text-brand-300 hover:text-white">
                  Add your first one
                </Link>
                .
              </div>
            ) : (
              <ul className="divide-y divide-white/5">
                {recent.map((item) => {
                  const isIncome = item.transaction_type === "income";
                  return (
                    <li
                      key={item.id}
                      className="flex items-center justify-between gap-3 px-5 py-3"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-white">
                          {item.description || item.category}
                        </p>
                        <p className="mt-0.5 text-xs text-slate-500">
                          {formatDate(item.transaction_date)} · {item.category}
                        </p>
                      </div>
                      <span
                        className={
                          isIncome
                            ? "shrink-0 text-sm font-semibold text-mint-400"
                            : "shrink-0 text-sm font-semibold text-rose-400"
                        }
                      >
                        {isIncome ? "+" : "−"}
                        {formatCurrency(item.amount)}
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}
