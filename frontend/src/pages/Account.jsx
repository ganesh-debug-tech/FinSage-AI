import { Link } from "react-router-dom";

import { useAuth } from "../context/AuthContext.jsx";

function initials(name = "") {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}

export default function Account() {
  const { user } = useAuth();

  const memberSince = user?.created_at
    ? new Date(user.created_at).toLocaleDateString(undefined, {
        year: "numeric",
        month: "long",
        day: "numeric",
      })
    : "—";

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="flex items-center gap-4">
        <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-400 to-brand-600 text-xl font-extrabold text-white shadow-lg shadow-brand-600/30">
          {initials(user?.name)}
        </span>
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-brand-400">
            Demo account
          </p>
          <h1 className="text-2xl font-bold tracking-tight text-white">{user?.name}</h1>
          <p className="text-sm text-slate-400">{user?.email}</p>
        </div>
      </div>

      <div className="mt-8 grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
          <p className="text-xs uppercase tracking-wider text-slate-500">Account ID</p>
          <p className="mt-1 font-mono text-lg font-semibold text-white">#{user?.id}</p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
          <p className="text-xs uppercase tracking-wider text-slate-500">Member since</p>
          <p className="mt-1 text-lg font-semibold text-white">{memberSince}</p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-ink-900/60 p-5">
          <p className="text-xs uppercase tracking-wider text-slate-500">Session</p>
          <p className="mt-1 flex items-center gap-2 text-lg font-semibold text-white">
            <span className="h-2 w-2 rounded-full bg-mint-400" /> JWT active
          </p>
        </div>
      </div>

      <section className="mt-6 rounded-2xl border border-mint-400/20 bg-mint-400/5 p-6">
        <h2 className="text-base font-semibold text-white">
          Phase 8 · Guardrails &amp; advice are live
        </h2>
        <ul className="mt-3 grid gap-2 text-sm text-slate-300 sm:grid-cols-2">
          <li>Finance-only guard declines off-topic and professional-advice questions</li>
          <li>Educational suggestions based on budgets, goals and savings rate</li>
          <li>Every figure computed from your own verified records</li>
          <li>Per-account chat throttling with a clear retry message</li>
        </ul>
        <div className="mt-4 flex flex-wrap gap-2">
          <Link
            to="/chat"
            className="rounded-xl bg-brand-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-600"
          >
            Ask FinSage AI
          </Link>
          <Link
            to="/budgets"
            className="rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm font-semibold text-slate-200 transition hover:bg-white/10"
          >
            Budgets
          </Link>
          <Link
            to="/dashboard"
            className="rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm font-semibold text-slate-200 transition hover:bg-white/10"
          >
            Dashboard
          </Link>
        </div>
      </section>

      <section className="mt-6 rounded-2xl border border-white/10 bg-ink-900/60 p-6">
        <h2 className="text-base font-semibold text-white">What's next</h2>
        <p className="mt-2 text-sm leading-relaxed text-slate-400">
          Expense forecasting, what-if savings simulations and downloadable reports
          arrive in Phase 9 and beyond. Each will read and write only your own records
          using the token from this session.
        </p>
      </section>
    </div>
  );
}
