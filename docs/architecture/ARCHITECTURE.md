# FinSage AI - System Architecture

> This document describes the architecture **as implemented through Phase 9 plus the Phase 10
> deployment scaffolding** (insights, ML category suggestions, calculators, CSV import/export,
> Docker and CI), and the planned design for later phases. Planned items are explicitly labelled.

## 1. High-level overview

FinSage AI is a three-tier web application:

```
┌──────────────────────────┐        HTTPS/JSON        ┌──────────────────────────┐
│  Frontend (React + Vite) │ ───────────────────────▶ │  Backend (FastAPI)       │
│  Tailwind UI, Router,    │ ◀─────────────────────── │  Routers → Services →    │
│  Axios, Recharts         │       REST responses     │  SQLAlchemy / pure-Py ML │
└──────────────────────────┘                          └────────────┬─────────────┘
                                                                    │
                                                     ┌──────────────▼─────────────┐
                                                     │  PostgreSQL (scoped by     │
                                                     │  authenticated user_id)    │
                                                     └────────────────────────────┘
                                                                    │
                                                     ┌──────────────▼─────────────┐
                                                      │  LLM API (optional)        │
                                                      │  rephrasing only           │
                                                     └────────────────────────────┘
```

**Core principle:** the LLM never receives unrestricted database access. All numeric results are
computed deterministically in Python/SQL; the LLM only interprets the question and phrases a
response around verified values.

## 2. Repository structure

```
FinSage_AI/
├── frontend/
│   ├── src/
│   │   ├── components/      reusable UI primitives
│   │   ├── pages/           route-level screens
│   │   ├── layouts/         app shell (header, nav, footer)
│   │   ├── dashboard/       dashboard widgets (Phase 5)
│   │   ├── services/        Axios API clients (incl. chat)
│   │   ├── hooks/           custom React hooks
│   │   ├── context/         auth / global state (Phase 3)
│   │   ├── assets/          images, icons
│   │   ├── App.jsx          route table
│   │   └── main.jsx         app bootstrap
│   ├── index.html
│   ├── vite.config.js
│   ├── package.json
│   ├── Dockerfile           multi-stage build served by nginx
│   └── nginx.conf           SPA history fallback + asset caching
├── backend/
│   ├── app/
│   │   ├── routes/          HTTP endpoints per module
│   │   ├── models/          SQLAlchemy ORM models (Phase 2)
│   │   ├── schemas/         Pydantic request/response models
│   │   ├── services/        business logic, user-scoped queries
│   │   ├── chatbot/         domain guard, intents, verified tools, throttle, optional LLM
│   │   ├── analytics/       financial analysis and reports
│   │   ├── ml/              pure-Python insights (forecasting, anomalies) + Naive Bayes categoriser
│   │   ├── core/            config, security utilities
│   │   ├── database.py      engine, session factory, Base
│   │   └── main.py          app factory, CORS, router registration
│   ├── Dockerfile
│   ├── tests/
│   └── requirements.txt
├── database/                schema.sql, migrations (Phase 2)
├── docs/                    architecture + project report
├── .github/workflows/       CI (backend tests, frontend build)
├── docker-compose.yml       PostgreSQL + backend + nginx frontend
└── README.md
```

## 3. Backend design

### Layering

```
route (validation, auth dependency)
   └── service (business rules, user-scoped queries)
          └── model / SQLAlchemy session
```

- **Routes** never contain raw business logic; they validate input and call services.
- **Services** always receive `user_id` and filter every query by it.
- **Models** are SQLAlchemy 2 declarative classes on a shared `Base`.

### Configuration (`app/core/config.py`)

- Pydantic `BaseSettings` reads `.env` / environment variables.
- No secrets are hardcoded; `.env.example` documents the schema.
- `cors_origins` derives the CORS allow-list from `FRONTEND_ORIGINS`.

### Database (`app/database.py`)

- `create_engine(..., pool_pre_ping=True)` with a `SessionLocal` factory.
- `get_db()` is the FastAPI dependency that yields and closes a session.
- The engine connects lazily, so the API boots before PostgreSQL is configured.
- SQLite is optionally supported for local smoke tests only (foreign keys are
  enabled per connection); PostgreSQL remains the target database.

### Data model (`app/models/`)

| Model | Table | Key rules |
| ----- | ----- | --------- |
| `User` | `users` | unique email, Argon2/bcrypt hash |
| `Transaction` | `transactions` | amount > 0, type in (income, expense), user+date/type/category indexes |
| `Budget` | `budgets` | monthly_limit > 0, unique (user, category, month, year) |
| `SavingsGoal` | `savings_goals` | target > 0, current >= 0, suggested-monthly-savings inputs |
| `ChatHistory` | `chat_history` | stores question + final verified response |
| `ExpenseCategory` | `expense_categories` | unique (user, category_name) |

- All child tables use `user_id` foreign keys with `ON DELETE CASCADE`.
- Every relationship is declared with SQLAlchemy 2 typed `Mapped[...]` mappings.
- `database/schema.sql` mirrors the ORM exactly; `alembic check` verifies parity.

### Migrations

- Alembic lives in `backend/alembic`; `env.py` reads `DATABASE_URL` from
  application settings (no credentials in `alembic.ini`).
- Initial revision `0001_initial_schema` creates all six tables, indexes and
  check constraints and was validated with upgrade, downgrade and
  `alembic check` against PostgreSQL 16.

### API surface (current + planned)

| Method | Path | Phase |
| ------ | ---- | ----- |
| GET | `/health` | 1 (implemented) |
| GET | `/health/db` | 2 (implemented) |
| POST | `/auth/register`, `/auth/login`, `/auth/logout`, GET `/auth/me` | 3 (implemented) |
| GET/POST | `/transactions`, GET/PUT/DELETE `/transactions/{id}`, GET `/transactions/categories` | 4 (implemented) |
| GET | `/dashboard/summary`, `/dashboard/charts` | 5 (implemented) |
| GET/POST/PUT/DELETE | `/budgets`, `/goals` | 6 (implemented) |
| POST | `/loans/emi` | implemented |
| GET | `/analytics/monthly`, `/analytics/categories` | 5 (implemented) |
| GET | `/analytics/forecast`, `/analytics/anomalies`, `/analytics/health`, `/analytics/subscriptions` | 9 (implemented) |
| GET | `/transactions/suggest-category`, POST `/transactions/import` | 9 (implemented) |
| POST | `/calculators/sip`, `/calculators/debt-payoff`, `/calculators/round-up` | 9 (implemented) |
| GET | `/budgets/suggestions` | 9 (implemented) |
| GET | `/reports/transactions.csv`, GET `/reports/monthly` | 9 (implemented) |
| POST | `/chat`, GET `/chat/history` | 7 (implemented) |
| GET | `/analytics/predictions` | future (superseded by `/analytics/forecast`) |

## 4. Frontend design

- **Bootstrap:** `main.jsx` mounts `<App />` inside `BrowserRouter`.
- **Routing:** `App.jsx` defines the route table; a persistent `MainLayout` provides header, nav and
  footer. Feature screens are added as nested routes per phase.
- **API layer:** `services/api.js` owns the Axios instance, base URL (`VITE_API_BASE_URL`) and a
  request interceptor that attaches `Authorization: Bearer <token>` from local storage.
- **Auth state:** `context/AuthContext.jsx` persists the JWT, restores and validates it via
  `/auth/me` on page load, and exposes `login`, `register` and `logout`.
- **Protected routes:** `components/ProtectedRoute.jsx` redirects unauthenticated users to
  `/login` and returns them to the originally requested path after login.
- **Styling:** Tailwind CSS v4 via `@tailwindcss/vite`; design tokens (navy/blue/mint/rose/amber)
  live in `src/index.css` under `@theme`.
- **Live integration check:** the landing page calls the real `/health` endpoint and renders
  connected / unreachable states with a retry action.
- **Dashboard:** `pages/Dashboard.jsx` lazy-loads Recharts (dynamic import in `App.jsx` so the
  charting library stays out of the initial bundle), loads summary + charts + recent transactions
  in parallel, and exposes a month picker.

## 5. Authentication flow (Phase 3)

```
POST /auth/register ──▶ validate payload ──▶ Argon2id hash ──▶ insert user
                                          └─ seed 10 default expense categories
                     ◀── JWT (sub = user id) + public user profile

POST /auth/login     ──▶ lookup by normalised email ──▶ verify Argon2id hash
                     ◀── JWT access token (type=access, exp)

Protected request    ──▶ HTTPBearer ──▶ decode JWT ──▶ load User by sub
                     ──▶ route uses current_user.id for every query
```

- Passwords are never returned or logged; only the hash is stored.
- Login failures always return the same `401 Invalid email or password` message.
- Unknown emails still perform a dummy hash verification to reduce timing leakage.
- Logout is stateless: the client discards the token (JWTs cannot be revoked without a
  server-side token store; documented as a limitation).

## 6. Transactions module (Phase 4)

```
GET    /transactions              filters: transaction_type, category, search,
                                  start_date, end_date; limit/offset pagination
POST   /transactions              category optional → keyword categoriser
GET    /transactions/{id}         user-scoped; 404 for other users
PUT    /transactions/{id}         partial update; category: null re-categorises
DELETE /transactions/{id}         204 on success
GET    /transactions/categories   user expense categories + default income list
```

- **Layering:** `routes/transactions.py` (validation + auth dependency) →
  `services/transaction_service.py` (user-scoped queries, pagination, category validation) →
  `models.Transaction`.
- **Categorisation:** `services/categorization.py` matches lower-cased, word-bounded keywords
  (longest keyword first) against the description. Expenses fall back to `Other`; income to
  `Other Income`.
- **Validation:** an expense category must exist in the user's `expense_categories`; an income
  category must be in `DEFAULT_INCOME_CATEGORIES`; otherwise `422`. Records owned by another user
  return `404` (not `403`) so ids cannot be probed.
- **Filtering:** `search` matches description or category (`ilike`), dates are inclusive, and a
  `total` count is returned alongside each page for pagination.
- **Frontend:** `pages/Transactions.jsx` debounces search (350 ms), keeps filter and page state,
  and reuses `TransactionFormModal` and `ConfirmDialog` for create/edit/delete.

## 7. Dashboard & analytics module (Phase 5)

```
GET /dashboard/summary?month&year                     KPIs + previous-month comparison
GET /dashboard/charts?month&year                      6-month trend + expense category mix
GET /analytics/monthly?months=6                       configurable monthly series (1-24)
GET /analytics/categories?month&year&transaction_type category totals and percentages
```

- All aggregations live in `services/analytics_service.py` as SQLAlchemy
  `SUM(CASE WHEN ...)/COUNT` queries filtered by `user_id`; no Python-side scanning of rows.
- **Formulas:** net savings = income − expenses; savings rate = net / income × 100
  (0 when income is 0); category percentages are relative to the period total; month-over-month
  change = (current − previous) / previous × 100, `null` when the previous value is 0.
- **Periods:** `month`/`year` are optional and default to the current calendar month; boundaries
  are `[start, next-month start)` so transaction dates are inclusive.
- **Frontend:** `pages/Dashboard.jsx` loads summary, charts and recent transactions in parallel,
  offers a month picker, and lazy-loads Recharts to keep the main bundle small.

## 8. Budgets & savings goals module (Phase 6)

```
GET    /budgets?month&year          budgets + live spent/remaining/percentage/status
POST   /budgets                     create a category limit (409 on duplicate period)
GET    /budgets/{id}                one budget with live spending
PUT    /budgets/{id}                update category/limit/period (409 on conflict)
DELETE /budgets/{id}                204 on success
GET    /goals                       goals + progress/pacing metrics
POST   /goals                       create a goal
GET    /goals/{id}                  one goal
PUT    /goals/{id}                  partial update, including current_amount
DELETE /goals/{id}                  204 on success
```

- **Budgets** are unique per `(user, category, month, year)`; the database unique constraint is
  the final guard and `IntegrityError` maps to `409`. Categories are validated against the
  user's expense categories (case-insensitive, canonicalised) and invalid ones return `422`.
- **Live spending** comes from a grouped `SUM` over the user's *expense* transactions in the same
  category and calendar month (`[start, next-month start)`). `status` is `exceeded` at ≥100%,
  `warning` at ≥80%, otherwise `ok`; `remaining` may be negative.
- **Goals** store `target_amount`, `current_amount` and `target_date`. Derived values:
  remaining = max(target − saved, 0); progress = saved / target × 100; days = target − today;
  months = max(1, ceil(days / 30)); suggested monthly = remaining / months. Status is
  `completed` when saved ≥ target, `overdue` when the date has passed and money is still
  outstanding (suggestion = full remainder), otherwise `active`.
- **Frontend:** `pages/Budgets.jsx` and `pages/Goals.jsx` reuse the modal/confirm patterns,
  month picker, progress bars and status badges; every mutation refetches the server view.

### Loan & EMI calculator

```
POST /loans/emi   { principal, annual_interest_rate, tenure_months }
```

- Deterministic maths live in `services/loan_service.py`: monthly rate `r = annual / 1200`,
  `EMI = P·r·(1+r)^n / ((1+r)^n − 1)`; a zero rate splits the principal evenly.
- The response includes EMI, total interest, total payment and the full amortisation
  schedule (opening balance, interest, principal, closing balance per month). Rounding on
  the final instalment is absorbed so the schedule closes to zero.
- Stateless and authenticated; nothing is persisted. `pages/Loans.jsx` offers an inline
  calculator with a months/years tenure toggle and a scrollable schedule.

## 9. ML insights, calculators and import/export (Phase 9)

All numeric work is deterministic and dependency-free (`app/ml/insights.py`,
`app/services/insights_service.py`, `app/services/calculator_service.py`); no pandas,
scikit-learn or multipart parser is required.

```
GET  /analytics/forecast        next-month expenses: linear trend blended with a 3-month average
GET  /analytics/anomalies       current-month expenses vs a 6-month category baseline (z-score >= 2)
GET  /analytics/health          0-100 score: savings rate 30, budgets 25, goals 20, stability 15, buffer 10
GET  /analytics/subscriptions   recurring payments detected from normalised descriptions + interval gaps
GET  /budgets/suggestions       3-month category average x1.05, rounded up to the nearest 100
POST /calculators/sip           future value of monthly investments + yearly schedule
POST /calculators/debt-payoff   avalanche/snowball simulation with optional extra payment
POST /calculators/round-up      ceil(amount / round_to) * round_to accumulated over N months
```

- **Forecast** (`blended_forecast`) averages a least-squares linear projection and a moving
  average per category; income is projected the same way, and net savings = income − expenses.
- **Anomalies** compare each current-month expense against the mean/standard deviation of the
  same category over the previous six months; a z-score at or above the threshold is flagged.
- **Health** combines the components above into a grade; each component carries its score, max
  score and a human-readable detail string.
- **Subscriptions** group expenses by a normalised description, keep groups with at least three
  occurrences at a regular interval, and estimate the monthly cost.
- **CSV import** accepts a JSON `csv_text` body (no `python-multipart`), auto-detects `type` and
  `category` columns, caps at 2000 rows, and reports per-row errors. `GET
  /reports/transactions.csv` streams a download with `Content-Disposition`.
- **Category suggestion** tries the keyword categoriser first, then a multinomial Naive Bayes
  model trained on the user's own categorised transactions (minimum 3 samples, confidence ≥ 0.6).
  The create/update path still uses the keyword categoriser, so behaviour there is unchanged.
- **Route ordering:** `/budgets/suggestions` is declared before `/budgets/{budget_id}` so the
  literal path is not captured as an id.

## 10. Chatbot module (Phase 7)

```
User question
  → POST /chat with JWT, resolves user_id
  → check_rate_limit(user_id)                        app/chatbot/rate_limit.py
      → 60s sliding window per user, 429 + Retry-After when exceeded
  → detect_intent(question, expense_categories)      app/chatbot/intents.py
      → domain guard: off-topic and investment/tax/legal/medical requests refused
      → period extraction (this/last month, year, last N days, month name, overall)
      → category match or category-breakdown request
      → intent name + Period + optional category
  → run_tool(db, user_id, intent)                    app/chatbot/tools.py
      → whitelisted, user-scoped SQL aggregates
      → deterministic answer string + JSON-serialisable facts
  → llm.rephrase(...)  (optional)                    app/chatbot/llm.py
      → skipped unless LLM_API_KEY/LLM_MODEL/LLM_BASE_URL are set
      → OpenAI-compatible /chat/completions via stdlib urllib, 8s timeout
      → any failure or invalid response falls back to the verified answer
  → persist ChatHistory(user_id, message, response)  app/chatbot/service.py
  → 201 ChatResponse(id, question, answer, intent, used_llm, created_at)
```

Intents: `spending_total`, `category_spending`, `income_total`, `balance`, `overview`,
`budget_status`, `goal_progress`, `recent_transactions`, `spending_forecast`, `what_if`,
`recommendations`, `emi`, `affordability`, `help`, `out_of_scope`, `unknown`. Money is formatted as `₹1,234.56`; every
answer is computed from rows belonging to the authenticated user. `GET /chat/history` returns
saved exchanges newest-first with `limit` (1–100, default 50) and `offset`.

**Domain guard (Phase 8):** deterministic keyword rules refuse general-purpose requests,
prompt-injection attempts, and investment, tax, legal or medical advice with a fixed message.
The guard runs before any tool or LLM call.

**Recommendations (Phase 8):** the `recommendations` intent combines budget statuses
(`exceeded`/`warning`), savings rate versus a 20% guideline, top-category concentration (≥40%)
and goal pacing into at most four educational suggestions, each derived from the user's own
period data. It never recommends specific securities or gives tax/legal advice.

**Forecast (Phase 9, chatbot):** the `spending_forecast` intent projects month-end expenses
from the current month's run rate: `average daily spend = month-to-date expenses / days
elapsed`, then `projected expenses = average daily spend × days in month`. Projected net
savings = recorded income − projected expenses. Past months report the completed actuals and
future months report "not started"; all inputs are the user's own transactions.

**What-if simulator (Phase 9, chatbot):** the `what_if` intent parses an optional amount or
percentage plus a direction (`more`/`less`, `increase`/`cut`) and a target (income, a named
expense category, total expenses, or extra savings). It recomputes the period's expenses,
income and net savings against the verified baseline and reports the difference. Parsing is
deterministic (`app/chatbot/intents.py`); the arithmetic lives in `app/chatbot/tools.py`.
Investment/tax/legal/medical what-ifs are still refused by the domain guard first.

**EMI and affordability (Phase 9):** the `emi` intent parses a principal, rate and tenure from
the question (defaults: 10% and 12 months) and reuses `loan_service.calculate_loan`; the
`affordability` intent compares a requested amount with the period's recorded income minus
expenses and reports the remaining surplus. Both are cash-flow estimates, not financial advice.

**Throttling (Phase 8):** `app/chatbot/rate_limit.py` keeps a per-user sliding 60-second
window in memory (`CHAT_RATE_LIMIT_PER_MINUTE`, default 20; `0` disables). Success responses
include `X-RateLimit-Limit`/`X-RateLimit-Remaining`; over-limit requests return `429` with
`Retry-After`. A multi-worker deployment would move counters to Redis.

The frontend (`pages/Chat.jsx`, `services/chat.js`) renders bubbles, restores history on open,
offers suggested prompts (including advice), shows the detected intent, and notes when an
answer was LLM-polished.

## 11. Security model

- Argon2id password hashing (pwdlib) with a dummy-hash timing mitigation on login.
- Signed JWT access tokens (PyJWT) with `sub`, `type=access`, `iat` and `exp` claims.
- Every query is scoped by `user_id` from the verified token, never from request body.
- Pydantic validation on all inputs; SQLAlchemy parameterisation prevents SQL injection.
- Secrets only via environment variables; never exposed to the frontend.
- Duplicate-email races are caught via the database unique index (409 response).
- Chat answers come only from whitelisted, user-scoped tools; the optional LLM never runs SQL.
- Chat is throttled per user (sliding 60s window) with `429` + `Retry-After`; history is user-scoped.
- Domain guard refuses off-topic and investment/tax/legal/medical requests before tool execution.
- JWT is stored in `localStorage` for this project. A production hardening step is
  httpOnly, SameSite cookies plus refresh-token rotation (listed under future work).

## 12. Phase status

| Phase | Deliverable | Status |
| ----- | ----------- | ------ |
| 1 | Setup, architecture, health-check integration | Complete |
| 2 | Database schema, ORM models, migrations | Complete |
| 3 | Authentication (Argon2id, JWT, protected routes) | Complete |
| 4 | Transactions | Complete |
| 5 | Dashboard & analytics | Complete |
| 6 | Budgets & savings | Complete |
| 7 | AI chatbot | Complete |
| 8 | Domain restriction & recommendations | Complete |
| 9 | Insights, ML suggestions, calculators, import/export, EMI & affordability chat | Complete |
| 10 | Testing & deployment (Docker Compose, GitHub Actions, 117 backend tests) | In progress |
