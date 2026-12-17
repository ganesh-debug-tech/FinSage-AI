import { Link, NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../context/AuthContext.jsx";

const navItems = [
  { label: "Dashboard", to: "/dashboard" },
  { label: "AI Assistant", to: "/chat" },
  { label: "Transactions", to: "/transactions" },
  { label: "Budgets", to: "/budgets" },
  { label: "Savings Goals", to: "/goals" },
  { label: "Loan & EMI", to: "/loans" },
  { label: "Planner", to: "/planner" },
  { label: "Reports", phase: "Phase 11" },
  { label: "Settings", phase: "Later" },
];

function MobileNavLink({ to, end = false, children }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        [
          "whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium transition",
          isActive
            ? "bg-brand-500/15 text-brand-300"
            : "text-slate-400 hover:text-slate-200",
        ].join(" ")
      }
    >
      {children}
    </NavLink>
  );
}

function Brand() {
  return (
    <Link to="/" className="flex items-center gap-3">
      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-brand-400 to-brand-600 text-lg font-extrabold text-white shadow-lg shadow-brand-600/30">
        F
      </span>
      <span className="leading-tight">
        <span className="block text-base font-bold tracking-tight text-white">
          FinSage <span className="text-brand-400">AI</span>
        </span>
        <span className="block text-[11px] font-medium uppercase tracking-[0.18em] text-slate-400">
          Personal Finance
        </span>
      </span>
    </Link>
  );
}

function initials(name = "") {
  return (
    name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0].toUpperCase())
      .join("") || "?"
  );
}

export default function MainLayout() {
  const { user } = useAuth();

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-30 border-b border-white/5 bg-ink-950/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <Brand />

          <nav className="hidden items-center gap-1 lg:flex" aria-label="Primary">
            <NavLink
              to="/account"
              className={({ isActive }) =>
                [
                  "rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-brand-500/15 text-brand-300"
                    : "text-slate-400 hover:text-slate-200",
                ].join(" ")
              }
            >
              Account
            </NavLink>
            {navItems.map((item) =>
              item.to ? (
                <NavLink
                  key={item.label}
                  to={item.to}
                  className={({ isActive }) =>
                    [
                      "rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-brand-500/15 text-brand-300"
                        : "text-slate-400 hover:text-slate-200",
                    ].join(" ")
                  }
                >
                  {item.label}
                </NavLink>
              ) : (
                <span
                  key={item.label}
                  title={`Available in ${item.phase}`}
                  className="cursor-not-allowed rounded-lg px-3 py-2 text-sm font-medium text-slate-600"
                >
                  {item.label}
                </span>
              )
            )}
          </nav>

          <div className="flex items-center gap-2">
            <span className="hidden rounded-full border border-brand-500/30 bg-brand-500/10 px-3 py-1 text-xs font-semibold text-brand-300 xl:inline-flex">
              Phase 8 · Advice
            </span>

            <Link
              to="/account"
              className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-2.5 py-1.5 text-sm font-medium text-slate-200 transition hover:bg-white/10"
            >
              <span className="flex h-6 w-6 items-center justify-center rounded-md bg-brand-500/20 text-[11px] font-bold text-brand-300">
                {initials(user?.name)}
              </span>
              <span className="hidden max-w-[6rem] truncate sm:inline">
                {user?.name?.split(" ")[0]}
              </span>
            </Link>
          </div>
        </div>

        <div className="border-t border-white/5 lg:hidden">
          <nav
            className="mx-auto flex w-full max-w-7xl items-center gap-1 overflow-x-auto px-4 py-2 sm:px-6"
            aria-label="Mobile"
          >
            <MobileNavLink to="/dashboard">Dashboard</MobileNavLink>
            <MobileNavLink to="/transactions">Transactions</MobileNavLink>
            <MobileNavLink to="/budgets">Budgets</MobileNavLink>
            <MobileNavLink to="/goals">Goals</MobileNavLink>
            <MobileNavLink to="/loans">Loan &amp; EMI</MobileNavLink>
            <MobileNavLink to="/planner">Planner</MobileNavLink>
            <MobileNavLink to="/chat">AI Chat</MobileNavLink>
            <MobileNavLink to="/account">Account</MobileNavLink>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-white/5 bg-ink-950">
        <div className="mx-auto flex w-full max-w-7xl flex-col gap-2 px-4 py-6 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8">
          <p>
            FinSage AI · B.Tech CSE (AI &amp; ML) final-year project · Educational use only.
          </p>
          <p>Not professional investment, tax or legal advice.</p>
        </div>
      </footer>
    </div>
  );
}
