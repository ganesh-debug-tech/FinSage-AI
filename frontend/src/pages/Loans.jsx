import { useState } from "react";

import FormField from "../components/FormField.jsx";
import { getApiErrorMessage } from "../services/api.js";
import { calculateEmi } from "../services/loans.js";
import { formatCurrency } from "../utils/format.js";

const DEFAULT_FORM = {
  principal: "500000",
  annual_interest_rate: "9.5",
  tenure: "5",
  unit: "years",
};

function amortizationRows(result, showAll) {
  const schedule = result.amortization_schedule;
  return showAll ? schedule : schedule.slice(0, 12);
}

export default function Loans() {
  const [form, setForm] = useState(DEFAULT_FORM);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [showAll, setShowAll] = useState(false);

  function update(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    const tenureValue = Number(form.tenure);
    const tenureMonths =
      form.unit === "years"
        ? Math.round(tenureValue * 12)
        : Math.round(tenureValue);

    setLoading(true);
    try {
      const data = await calculateEmi({
        principal: Number(form.principal),
        annual_interest_rate: Number(form.annual_interest_rate),
        tenure_months: tenureMonths,
      });
      setResult(data);
      setShowAll(false);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to calculate the EMI."));
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  const rows = result ? amortizationRows(result, showAll) : [];

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <header>
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
          Loan planning
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-white">
          Loan &amp; EMI calculator
        </h1>
        <p className="mt-1.5 text-sm text-slate-400">
          Estimate your monthly instalment, total interest and repayment schedule.
        </p>
      </header>

      <div className="mt-6 grid gap-6 lg:grid-cols-[360px,1fr]">
        <form
          onSubmit={handleSubmit}
          className="h-fit rounded-2xl border border-white/10 bg-ink-900/60 p-5"
        >
          <h2 className="text-sm font-semibold text-white">Loan details</h2>
          <div className="mt-4 space-y-4">
            <FormField
              id="principal"
              label="Loan amount"
              type="number"
              min="1"
              step="0.01"
              inputMode="decimal"
              value={form.principal}
              onChange={(event) => update("principal", event.target.value)}
              placeholder="500000"
            />

            <FormField
              id="annual_interest_rate"
              label="Annual interest rate (%)"
              type="number"
              min="0"
              max="100"
              step="0.01"
              inputMode="decimal"
              value={form.annual_interest_rate}
              onChange={(event) =>
                update("annual_interest_rate", event.target.value)
              }
              placeholder="9.5"
            />

            <div>
              <label
                htmlFor="tenure"
                className="mb-1.5 block text-sm font-medium text-slate-300"
              >
                Loan tenure
              </label>
              <div className="flex gap-2">
                <input
                  id="tenure"
                  type="number"
                  min="1"
                  step="1"
                  inputMode="numeric"
                  value={form.tenure}
                  onChange={(event) => update("tenure", event.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
                />
                <select
                  aria-label="Tenure unit"
                  value={form.unit}
                  onChange={(event) => update("unit", event.target.value)}
                  className="rounded-xl border border-white/10 bg-ink-850 px-3 py-2.5 text-sm text-slate-200 outline-none focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
                >
                  <option value="months">Months</option>
                  <option value="years">Years</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? "Calculating…" : "Calculate EMI"}
            </button>
          </div>

          <p className="mt-4 text-xs text-slate-500">
            Estimates assume a fixed interest rate and equal monthly instalments.
            Actual terms depend on your lender.
          </p>
        </form>

        <div className="space-y-6">
          {error && (
            <p
              role="alert"
              className="rounded-xl border border-rose-400/20 bg-rose-400/5 px-4 py-3 text-sm text-rose-300"
            >
              {error}
            </p>
          )}

          {result ? (
            <>
              <section
                aria-label="EMI summary"
                className="grid gap-4 sm:grid-cols-2"
              >
                <div className="rounded-2xl border border-brand-500/30 bg-brand-500/10 p-5 sm:col-span-2">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-brand-300">
                    Monthly EMI
                  </p>
                  <p className="mt-2 text-3xl font-bold tracking-tight text-white">
                    {formatCurrency(result.emi)}
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    {result.tenure_months} monthly instalments ·{" "}
                    {result.annual_interest_rate}% annual rate
                  </p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                    Total interest
                  </p>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-amber-400">
                    {formatCurrency(result.total_interest)}
                  </p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
                    Total payment
                  </p>
                  <p className="mt-2 text-2xl font-bold tracking-tight text-white">
                    {formatCurrency(result.total_payment)}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Principal {formatCurrency(result.principal)}
                  </p>
                </div>
              </section>

              <section className="overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/5 px-5 py-3">
                  <h2 className="text-sm font-semibold text-white">
                    Repayment schedule
                  </h2>
                  <p className="text-xs text-slate-500">
                    {showAll
                      ? `All ${result.amortization_schedule.length} instalments`
                      : `First ${rows.length} of ${result.amortization_schedule.length}`}
                  </p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[560px] text-left text-sm">
                    <thead>
                      <tr className="text-xs uppercase tracking-wider text-slate-500">
                        <th className="px-4 py-2.5 font-semibold">Month</th>
                        <th className="px-4 py-2.5 text-right font-semibold">EMI</th>
                        <th className="px-4 py-2.5 text-right font-semibold">Interest</th>
                        <th className="px-4 py-2.5 text-right font-semibold">Principal</th>
                        <th className="px-4 py-2.5 text-right font-semibold">Balance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {rows.map((row) => (
                        <tr key={row.month} className="text-slate-300">
                          <td className="px-4 py-2.5 font-medium text-white">
                            {row.month}
                          </td>
                          <td className="px-4 py-2.5 text-right">
                            {formatCurrency(row.emi)}
                          </td>
                          <td className="px-4 py-2.5 text-right text-amber-400/90">
                            {formatCurrency(row.interest)}
                          </td>
                          <td className="px-4 py-2.5 text-right">
                            {formatCurrency(row.principal)}
                          </td>
                          <td className="px-4 py-2.5 text-right text-slate-400">
                            {formatCurrency(row.closing_balance)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {result.amortization_schedule.length > 12 && (
                  <div className="border-t border-white/5 px-5 py-3 text-center">
                    <button
                      type="button"
                      onClick={() => setShowAll((value) => !value)}
                      className="text-xs font-semibold text-brand-300 transition hover:text-brand-200"
                    >
                      {showAll ? "Show first 12 instalments" : "Show full schedule"}
                    </button>
                  </div>
                )}
              </section>
            </>
          ) : (
            !error && (
              <div className="flex h-full flex-col items-center justify-center gap-3 rounded-2xl border border-white/10 bg-ink-900/60 px-6 py-16 text-center">
                <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-500/10 text-xl font-bold text-brand-300">
                  ₹
                </span>
                <h2 className="text-base font-semibold text-white">
                  Plan a loan repayment
                </h2>
                <p className="max-w-sm text-sm text-slate-400">
                  Enter the amount, interest rate and tenure, then calculate to see
                  your EMI and how each payment splits between interest and principal.
                </p>
              </div>
            )
          )}
        </div>
      </div>
    </div>
  );
}
