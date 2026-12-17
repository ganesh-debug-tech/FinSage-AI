import { useState } from "react";

import FormField from "../components/FormField.jsx";
import { getApiErrorMessage } from "../services/api.js";
import {
  calculateDebtPayoff,
  calculateRoundUp,
  calculateSip,
} from "../services/calculators.js";
import { formatCurrency } from "../utils/format.js";

const TABS = [
  { id: "sip", label: "SIP growth" },
  { id: "debt", label: "Debt payoff" },
  { id: "roundup", label: "Round-up savings" },
];

const inputClass =
  "w-full rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20";

function ErrorNote({ message }) {
  if (!message) return null;
  return (
    <p
      role="alert"
      className="rounded-xl border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-sm text-rose-300"
    >
      {message}
    </p>
  );
}

function StatCard({ label, value, accent = "text-white", hint }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
      <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
        {label}
      </p>
      <p className={`mt-2 text-2xl font-bold tracking-tight ${accent}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

function SubmitButton({ loading, children, idleLabel }) {
  return (
    <button
      type="submit"
      disabled={loading}
      className="w-full rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-60"
    >
      {loading ? "Calculating…" : idleLabel || children}
    </button>
  );
}

function SipCalculator() {
  const [form, setForm] = useState({
    monthly_investment: "10000",
    annual_return_rate: "12",
    years: "10",
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      setResult(
        await calculateSip({
          monthly_investment: Number(form.monthly_investment),
          annual_return_rate: Number(form.annual_return_rate),
          years: Number(form.years),
        })
      );
    } catch (err) {
      setResult(null);
      setError(getApiErrorMessage(err, "Unable to calculate the SIP projection."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[340px,1fr]">
      <form
        onSubmit={handleSubmit}
        className="h-fit rounded-2xl border border-white/10 bg-ink-900/60 p-5"
      >
        <h2 className="text-sm font-semibold text-white">Monthly investment</h2>
        <div className="mt-4 space-y-4">
          <FormField
            id="monthly_investment"
            name="monthly_investment"
            type="number"
            label="Monthly SIP (INR)"
            min="1"
            step="0.01"
            inputMode="decimal"
            value={form.monthly_investment}
            onChange={update}
          />
          <FormField
            id="sip_rate"
            name="annual_return_rate"
            type="number"
            label="Expected annual return (%)"
            min="0"
            max="100"
            step="0.1"
            inputMode="decimal"
            value={form.annual_return_rate}
            onChange={update}
          />
          <FormField
            id="years"
            name="years"
            type="number"
            label="Investment horizon (years)"
            min="1"
            max="50"
            step="1"
            inputMode="numeric"
            value={form.years}
            onChange={update}
          />
          <SubmitButton loading={loading} idleLabel="Project growth" />
        </div>
      </form>

      <div className="space-y-4">
        <ErrorNote message={error} />
        {result ? (
          <>
            <section className="grid gap-4 sm:grid-cols-3">
              <StatCard
                label="Invested"
                value={formatCurrency(result.invested)}
                accent="text-slate-200"
              />
              <StatCard
                label="Projected value"
                value={formatCurrency(result.future_value)}
                accent="text-mint-400"
              />
              <StatCard
                label="Estimated gains"
                value={formatCurrency(result.estimated_gains)}
                accent="text-amber-400"
              />
            </section>
            <section className="overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60">
              <div className="border-b border-white/5 px-5 py-3">
                <h2 className="text-sm font-semibold text-white">Year-by-year</h2>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[420px] text-left text-sm">
                  <thead>
                    <tr className="text-xs uppercase tracking-wider text-slate-500">
                      <th className="px-4 py-2.5 font-semibold">Year</th>
                      <th className="px-4 py-2.5 text-right font-semibold">Invested</th>
                      <th className="px-4 py-2.5 text-right font-semibold">Value</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {result.schedule.map((row) => (
                      <tr key={row.year} className="text-slate-300">
                        <td className="px-4 py-2.5 font-medium text-white">{row.year}</td>
                        <td className="px-4 py-2.5 text-right">
                          {formatCurrency(row.invested)}
                        </td>
                        <td className="px-4 py-2.5 text-right text-mint-400">
                          {formatCurrency(row.value)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        ) : (
          !error && (
            <div className="flex h-full flex-col items-center justify-center gap-2 rounded-2xl border border-white/10 bg-ink-900/60 px-6 py-16 text-center">
              <h2 className="text-base font-semibold text-white">Plan a monthly SIP</h2>
              <p className="max-w-sm text-sm text-slate-400">
                See how small, regular investments can compound over time.
              </p>
            </div>
          )
        )}
      </div>
    </div>
  );
}

const EMPTY_DEBT = {
  name: "",
  balance: "",
  annual_interest_rate: "",
  minimum_payment: "",
};

function DebtCalculator() {
  const [debts, setDebts] = useState([
    {
      name: "Credit card",
      balance: "50000",
      annual_interest_rate: "18",
      minimum_payment: "2000",
    },
  ]);
  const [extra, setExtra] = useState("0");
  const [strategy, setStrategy] = useState("avalanche");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function updateDebt(index, field, value) {
    setDebts((current) =>
      current.map((debt, position) =>
        position === index ? { ...debt, [field]: value } : debt
      )
    );
  }

  function addDebt() {
    setDebts((current) => [...current, { ...EMPTY_DEBT }]);
  }

  function removeDebt(index) {
    setDebts((current) => current.filter((_, position) => position !== index));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      setResult(
        await calculateDebtPayoff({
          debts: debts.map((debt) => ({
            name: debt.name,
            balance: Number(debt.balance),
            annual_interest_rate: Number(debt.annual_interest_rate),
            minimum_payment: Number(debt.minimum_payment),
          })),
          extra_monthly_payment: Number(extra) || 0,
          strategy,
        })
      );
    } catch (err) {
      setResult(null);
      setError(getApiErrorMessage(err, "Unable to calculate the payoff plan."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[380px,1fr]">
      <form
        onSubmit={handleSubmit}
        className="h-fit rounded-2xl border border-white/10 bg-ink-900/60 p-5"
      >
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Your debts</h2>
          <button
            type="button"
            onClick={addDebt}
            className="rounded-lg px-2 py-1 text-xs font-semibold text-brand-300 hover:bg-brand-500/10"
          >
            + Add
          </button>
        </div>

        <div className="mt-3 space-y-3">
          {debts.map((debt, index) => (
            <div
              key={index}
              className="rounded-xl border border-white/10 bg-ink-850/60 p-3"
            >
              <div className="flex items-center gap-2">
                <input
                  aria-label={`Debt ${index + 1} name`}
                  placeholder="Debt name"
                  value={debt.name}
                  onChange={(event) => updateDebt(index, "name", event.target.value)}
                  className={inputClass}
                />
                {debts.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeDebt(index)}
                    aria-label={`Remove debt ${index + 1}`}
                    className="rounded-lg px-2 py-1 text-slate-500 hover:bg-rose-400/10 hover:text-rose-300"
                  >
                    ✕
                  </button>
                )}
              </div>
              <div className="mt-2 grid grid-cols-3 gap-2">
                <input
                  aria-label={`Debt ${index + 1} balance`}
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="Balance"
                  value={debt.balance}
                  onChange={(event) =>
                    updateDebt(index, "balance", event.target.value)
                  }
                  className={inputClass}
                />
                <input
                  aria-label={`Debt ${index + 1} interest rate`}
                  type="number"
                  min="0"
                  max="100"
                  step="0.1"
                  placeholder="Rate %"
                  value={debt.annual_interest_rate}
                  onChange={(event) =>
                    updateDebt(index, "annual_interest_rate", event.target.value)
                  }
                  className={inputClass}
                />
                <input
                  aria-label={`Debt ${index + 1} minimum payment`}
                  type="number"
                  min="0"
                  step="0.01"
                  placeholder="Min pay"
                  value={debt.minimum_payment}
                  onChange={(event) =>
                    updateDebt(index, "minimum_payment", event.target.value)
                  }
                  className={inputClass}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <FormField
            id="extra"
            type="number"
            label="Extra monthly (INR)"
            min="0"
            step="0.01"
            inputMode="decimal"
            value={extra}
            onChange={(event) => setExtra(event.target.value)}
          />
          <div>
            <label
              htmlFor="strategy"
              className="mb-1.5 block text-sm font-medium text-slate-300"
            >
              Strategy
            </label>
            <select
              id="strategy"
              value={strategy}
              onChange={(event) => setStrategy(event.target.value)}
              className={inputClass}
            >
              <option value="avalanche">Avalanche (highest rate first)</option>
              <option value="snowball">Snowball (smallest balance first)</option>
            </select>
          </div>
        </div>

        <div className="mt-4">
          <SubmitButton loading={loading} idleLabel="Build payoff plan" />
        </div>
      </form>

      <div className="space-y-4">
        <ErrorNote message={error} />
        {result ? (
          <>
            <section className="grid gap-4 sm:grid-cols-3">
              <StatCard
                label="Debt-free in"
                value={`${result.months_to_debt_free} mo`}
                accent="text-mint-400"
              />
              <StatCard
                label="Interest paid"
                value={formatCurrency(result.total_interest_paid)}
                accent="text-rose-400"
              />
              <StatCard
                label="Total paid"
                value={formatCurrency(result.total_paid)}
                accent="text-slate-200"
              />
            </section>
            <section className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
              <h2 className="text-sm font-semibold text-white">Payoff order</h2>
              <ol className="mt-2 space-y-1 text-sm text-slate-300">
                {result.payoff_order.map((name, index) => (
                  <li key={name}>
                    {index + 1}. {name}
                  </li>
                ))}
              </ol>
              {result.truncated && (
                <p className="mt-2 text-xs text-amber-400">
                  Schedule truncated at the simulation limit.
                </p>
              )}
            </section>
            <section className="overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60">
              <div className="border-b border-white/5 px-5 py-3">
                <h2 className="text-sm font-semibold text-white">Balance over time</h2>
              </div>
              <div className="max-h-80 overflow-auto">
                <table className="w-full min-w-[420px] text-left text-sm">
                  <thead className="sticky top-0 bg-ink-900">
                    <tr className="text-xs uppercase tracking-wider text-slate-500">
                      <th className="px-4 py-2.5 font-semibold">Month</th>
                      <th className="px-4 py-2.5 text-right font-semibold">Balance</th>
                      <th className="px-4 py-2.5 text-right font-semibold">Interest</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {result.months.map((row) => (
                      <tr key={row.month} className="text-slate-300">
                        <td className="px-4 py-2 font-medium text-white">
                          {row.month}
                        </td>
                        <td className="px-4 py-2 text-right">
                          {formatCurrency(row.total_balance)}
                        </td>
                        <td className="px-4 py-2 text-right text-amber-400/90">
                          {formatCurrency(row.total_interest)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        ) : (
          !error && (
            <div className="flex h-full flex-col items-center justify-center gap-2 rounded-2xl border border-white/10 bg-ink-900/60 px-6 py-16 text-center">
              <h2 className="text-base font-semibold text-white">Plan your debt payoff</h2>
              <p className="max-w-sm text-sm text-slate-400">
                Compare the avalanche and snowball strategies and see when you become
                debt-free.
              </p>
            </div>
          )
        )}
      </div>
    </div>
  );
}

function parseAmounts(value) {
  return value
    .split(/[\s,;]+/)
    .map((part) => part.trim())
    .filter(Boolean)
    .map(Number)
    .filter((number) => Number.isFinite(number) && number > 0);
}

function RoundUpCalculator() {
  const [form, setForm] = useState({
    amounts: "120, 340.5, 89.99, 215",
    months: "12",
    round_to: "10",
    annual_return_rate: "0",
  });
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const amounts = parseAmounts(form.amounts);
    if (amounts.length === 0) {
      setError("Enter at least one positive transaction amount.");
      return;
    }
    setError("");
    setLoading(true);
    try {
      setResult(
        await calculateRoundUp({
          transaction_amounts: amounts,
          months: Number(form.months),
          round_to: Number(form.round_to),
          annual_return_rate: Number(form.annual_return_rate),
        })
      );
    } catch (err) {
      setResult(null);
      setError(getApiErrorMessage(err, "Unable to calculate round-up savings."));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[340px,1fr]">
      <form
        onSubmit={handleSubmit}
        className="h-fit rounded-2xl border border-white/10 bg-ink-900/60 p-5"
      >
        <h2 className="text-sm font-semibold text-white">Round-up settings</h2>
        <div className="mt-4 space-y-4">
          <div>
            <label
              htmlFor="amounts"
              className="mb-1.5 block text-sm font-medium text-slate-300"
            >
              Transaction amounts
            </label>
            <textarea
              id="amounts"
              name="amounts"
              rows={3}
              value={form.amounts}
              onChange={update}
              placeholder="65, 240.5, 899"
              className={`${inputClass} resize-y`}
            />
            <p className="mt-1.5 text-xs text-slate-500">
              Separate amounts with commas or new lines.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <FormField
              id="roundup_months"
              name="months"
              type="number"
              label="Months"
              min="1"
              max="120"
              step="1"
              value={form.months}
              onChange={update}
            />
            <FormField
              id="round_to"
              name="round_to"
              type="number"
              label="Round to (INR)"
              min="1"
              step="1"
              value={form.round_to}
              onChange={update}
            />
          </div>
          <FormField
            id="roundup_rate"
            name="annual_return_rate"
            type="number"
            label="Expected annual return (%)"
            min="0"
            max="100"
            step="0.1"
            value={form.annual_return_rate}
            onChange={update}
          />
          <SubmitButton loading={loading} idleLabel="Estimate savings" />
        </div>
      </form>

      <div className="space-y-4">
        <ErrorNote message={error} />
        {result ? (
          <>
            <section className="grid gap-4 sm:grid-cols-3">
              <StatCard
                label="Monthly round-up"
                value={formatCurrency(result.monthly_roundup)}
                accent="text-slate-200"
                hint={`rounded to ${formatCurrency(result.round_to)}`}
              />
              <StatCard
                label="Total saved"
                value={formatCurrency(result.total_saved)}
                accent="text-mint-400"
                hint={`over ${result.months} months`}
              />
              <StatCard
                label="Projected value"
                value={formatCurrency(result.projected_value)}
                accent="text-amber-400"
                hint={`gains ${formatCurrency(result.estimated_gains)}`}
              />
            </section>
            <div className="rounded-2xl border border-brand-500/20 bg-brand-500/5 p-5 text-sm text-slate-300">
              Rounding up spare change across your purchases could build roughly{" "}
              <span className="font-semibold text-white">
                {formatCurrency(result.total_saved)}
              </span>{" "}
              over {result.months} months with no extra effort.
            </div>
          </>
        ) : (
          !error && (
            <div className="flex h-full flex-col items-center justify-center gap-2 rounded-2xl border border-white/10 bg-ink-900/60 px-6 py-16 text-center">
              <h2 className="text-base font-semibold text-white">Turn spare change into savings</h2>
              <p className="max-w-sm text-sm text-slate-400">
                Round up everyday purchases and see how the difference adds up.
              </p>
            </div>
          )
        )}
      </div>
    </div>
  );
}

export default function Planner() {
  const [activeTab, setActiveTab] = useState("sip");

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6 lg:px-8">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
          Planning tools
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
          Calculators &amp; planner
        </h1>
        <p className="mt-1.5 text-sm text-slate-400">
          Project investments, plan debt payoff and estimate round-up savings.
        </p>
      </header>

      <div className="mt-6 flex flex-wrap gap-2">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={[
              "rounded-xl px-4 py-2 text-sm font-semibold transition",
              activeTab === tab.id
                ? "bg-brand-500/15 text-brand-300"
                : "text-slate-400 hover:bg-white/5 hover:text-slate-200",
            ].join(" ")}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {activeTab === "sip" && <SipCalculator />}
        {activeTab === "debt" && <DebtCalculator />}
        {activeTab === "roundup" && <RoundUpCalculator />}
      </div>
    </div>
  );
}
