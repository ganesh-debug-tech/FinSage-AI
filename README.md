# FinSage AI

**Intelligent Personal Finance Management and Conversational Analytics Chatbot**

FinSage AI is a full-stack, AI-powered personal finance application. It tracks income and
expenses, manages budgets and savings goals, analyses spending behaviour, and lets a user ask
natural-language questions that are answered from **their own database records** (never invented
figures). The chatbot is restricted to personal finance and is backed by deterministic Python/SQL
calculations; the LLM only explains verified results.

---

## Project status

| Phase | Scope | Status |
| ----- | ----- | ------ |
| 1 | Project setup, architecture, backend/frontend skeleton | Complete |
| 2 | Database configuration, ORM models, migrations | Complete |
| 3 | Authentication (Argon2id + JWT, protected routes) | Complete |
| 4 | Transaction management | Complete |
| 5 | Dashboard and analytics | Complete |
| 6 | Budgets and savings goals | Complete |
| 7 | AI chatbot integration | Complete |
| 8 | Domain restriction and recommendations | Complete |
| 9 | What-if simulator, forecasting, ML insights | Complete |
| 10 | Testing and deployment (Docker, CI) | In progress (Docker Compose + GitHub Actions shipped) |

> Development follows the incremental plan in the project brief. Only implemented features are
> documented; nothing here should be read as a claim about future phases.

---

## Technology stack

- **Frontend:** React 19, Vite 8, JavaScript, Tailwind CSS 4, React Router 7, Axios, Recharts
- **Backend:** Python 3.15, FastAPI, Pydantic v2, SQLAlchemy 2, JWT, Argon2/bcrypt
- **Database:** PostgreSQL 16 via SQLAlchemy 2 + Alembic
- **AI/ML:** deterministic rule-based intent routing + verified SQL tools, optional OpenAI-compatible LLM for phrasing only, and dependency-free pure-Python statistics (linear trend + moving average forecasting, z-score anomaly detection, financial health score, recurring-payment detection) plus a small Naive Bayes category suggester

---

## Repository layout

```
FinSage_AI/
├── backend/            FastAPI application (API, models, services, AI, analytics)
├── frontend/           React + Vite + Tailwind single-page application
├── database/           SQL schema and migrations
├── docs/               Architecture and project report material
├── .github/workflows/  GitHub Actions CI (backend tests + frontend build)
├── docker-compose.yml  PostgreSQL + FastAPI + nginx frontend
├── .gitignore
└── README.md
```

---

## Prerequisites

- Node.js 20.19+ or 22.12+ and npm (required by Vite 8; verified with Node 24 / npm 11)
- Python 3.11+ (verified with Python 3.15)
- PostgreSQL 14+ (needed from Phase 2)

---

## Quick start

### Database

Create a PostgreSQL role/database and apply the schema - see
[`database/README.md`](database/README.md). Then set `DATABASE_URL` in
`backend/.env` and run the migration:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
```

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env   # then edit DATABASE_URL / JWT_SECRET_KEY
uvicorn app.main:app --reload --port 8000
```

Open the interactive API docs: <http://localhost:8000/docs>

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open <http://localhost:5173>. The landing page calls the backend `/health` endpoint and shows the
live connection status, proving end-to-end wiring.

### Docker Compose (one command)

```powershell
docker compose up --build
```

This starts PostgreSQL 16, the FastAPI backend (runs `alembic upgrade head` on boot) and the
built React app served by nginx. Open <http://localhost:8080>; the API stays at
<http://localhost:8000>. Set a real `JWT_SECRET_KEY` in the environment or a `.env` next to
`docker-compose.yml` before using it beyond local development.

---

## Implemented API endpoints (Phases 1-10)

| Method | Path | Purpose |
| ------ | ---- | ------- |
| GET | `/health` | Liveness check |
| GET | `/health/db` | Database readiness check |
| POST | `/auth/register` | Create account + return JWT (seeds default categories) |
| POST | `/auth/login` | Verify credentials + return JWT |
| GET | `/auth/me` | Current user profile (Bearer token required) |
| POST | `/auth/logout` | Stateless logout acknowledgement |
| GET | `/transactions` | List own transactions (type/category/date/search filters, pagination) |
| POST | `/transactions` | Create a transaction (auto-categorised when category is omitted) |
| GET | `/transactions/{id}` | Single transaction (404 for other users' records) |
| PUT | `/transactions/{id}` | Update; `category: null` triggers re-categorisation |
| DELETE | `/transactions/{id}` | Delete own transaction (`204`) |
| GET | `/transactions/categories` | Expense categories + default income categories |
| GET | `/dashboard/summary` | Month KPIs (income, expenses, net, savings rate, prior-month comparison) |
| GET | `/dashboard/charts` | Six-month trend + current-month expense category mix |
| GET | `/analytics/monthly` | Income/expense series for the last `months` (1-24) |
| GET | `/analytics/categories` | Category totals/percentages for a month and type |
| GET | `/budgets` | Budgets for a month with live spending, remaining and alerts |
| POST | `/budgets` | Create a category budget (409 on duplicate period/category) |
| GET/PUT/DELETE | `/budgets/{id}` | Read, update or delete a budget |
| GET | `/goals` | Savings goals with progress and pacing metrics |
| POST | `/goals` | Create a savings goal |
| GET/PUT/DELETE | `/goals/{id}` | Read, update (incl. amount saved) or delete a goal |
| POST | `/loans/emi` | EMI, total interest/payment and amortisation schedule for a loan |
| GET | `/analytics/forecast` | Next-month expense forecast (linear trend blended with moving average) |
| GET | `/analytics/anomalies` | Expenses that deviate from the category baseline (z-score) |
| GET | `/analytics/health` | 0-100 financial health score with five weighted components |
| GET | `/analytics/subscriptions` | Detected recurring payments and estimated monthly cost |
| GET | `/budgets/suggestions` | Recommended monthly limits from recent category spending |
| GET | `/transactions/suggest-category` | Category suggestion from keywords or a Naive Bayes model |
| POST | `/transactions/import` | Import transactions from CSV text (date/amount/type/category mapping) |
| GET | `/reports/transactions.csv` | Download own transactions as CSV (`start_date`/`end_date` optional) |
| GET | `/reports/monthly` | Deterministic monthly summary (KPIs, forecast, health, top category) |
| POST | `/calculators/sip` | SIP future value, invested amount, gains and yearly schedule |
| POST | `/calculators/debt-payoff` | Debt payoff plan with avalanche/snowball strategies |
| POST | `/calculators/round-up` | Spare-change round-up savings projection |
| POST | `/chat` | Ask a finance question; answer computed from own records (`201`) |
| GET | `/chat/history` | Saved question/answer history, newest first (`limit`, `offset`) |

## Environment variables

Secrets are **never** committed. Each app ships a `.env.example`; copy it to `.env` locally.
All API keys, database URLs and JWT secrets are read from the environment.

The chatbot works without an LLM. Setting `LLM_API_KEY`, `LLM_MODEL` and `LLM_BASE_URL`
(OpenAI-compatible) enables optional rephrasing of the verified answer; failures fall back to
the deterministic response. `CHAT_RATE_LIMIT_PER_MINUTE` (default 20) tunes the per-user chat
throttle; `0` disables it.

---

## Verifying the setup

```powershell
# Backend liveness + database readiness
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/health/db

# Confirm models and migrations agree (no pending operations)
cd backend
alembic check

# Frontend production build check
cd frontend
npm run build
```

Expected: `/health` returns `{"status":"ok", ...}`, `/health/db` returns
`{"status":"ok","database":"postgresql",...}`, `alembic check` reports
`No new upgrade operations detected.`, and the frontend builds without errors.

### Authentication smoke test

```powershell
$body = @{ name = "Demo User"; email = "demo@example.com"; password = "DemoPass123" } | ConvertTo-Json
$auth = Invoke-RestMethod -Method Post -Uri http://localhost:8000/auth/register -ContentType application/json -Body $body
Invoke-RestMethod http://localhost:8000/auth/me -Headers @{ Authorization = "Bearer $($auth.access_token)" }
```

In the browser, open <http://localhost:5173/register>, create an account, and you are
routed to the protected `/account` page. Refreshing restores the session from the
stored JWT (validated via `/auth/me`).

### Transactions smoke test

```powershell
$headers = @{ Authorization = "Bearer $($auth.access_token)" }
$tx = @{
  amount = 250
  description = "Ola ride to campus"
  transaction_date = (Get-Date -Format "yyyy-MM-dd")
  transaction_type = "expense"
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/transactions -Headers $headers -ContentType application/json -Body $tx
Invoke-RestMethod "http://localhost:8000/transactions?search=ola&limit=10" -Headers $headers
```

The created transaction should be auto-categorised (for example `Transportation`).
In the app, `/transactions` provides filtering, search, pagination, editing and deletion.

### Dashboard smoke test

```powershell
Invoke-RestMethod http://localhost:8000/dashboard/summary -Headers $headers
Invoke-RestMethod http://localhost:8000/dashboard/charts -Headers $headers
Invoke-RestMethod "http://localhost:8000/analytics/monthly?months=6" -Headers $headers
```

Totals are computed with user-scoped SQL aggregates. In the app, `/dashboard` shows KPI cards, a
six-month income/expense trend, the expense category mix and recent transactions.

### Budgets and goals smoke test

```powershell
$budget = @{ category = "Food"; monthly_limit = 10000; month = (Get-Date).Month; year = (Get-Date).Year } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/budgets -Headers $headers -ContentType application/json -Body $budget
Invoke-RestMethod http://localhost:8000/budgets -Headers $headers

$goal = @{ goal_name = "Emergency fund"; target_amount = 60000; current_amount = 10000; target_date = "2027-06-30" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/goals -Headers $headers -ContentType application/json -Body $goal
Invoke-RestMethod http://localhost:8000/goals -Headers $headers
```

In the app, `/budgets` shows limit vs. spending with 80%/100% alerts, and `/goals` shows
progress bars plus the suggested monthly amount.

### Loan & EMI smoke test

```powershell
$loan = @{ principal = 500000; annual_interest_rate = 9.5; tenure_months = 60 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/loans/emi -Headers $headers -ContentType application/json -Body $loan
```

The response contains the monthly EMI, total interest, total payment and a full
month-by-month amortisation schedule. In the app, `/loans` provides an EMI calculator
(amount, rate and tenure in months or years) with the repayment table.

### AI insights, import/export and calculators smoke test

```powershell
Invoke-RestMethod http://localhost:8000/analytics/health -Headers $headers
Invoke-RestMethod http://localhost:8000/analytics/forecast -Headers $headers
Invoke-RestMethod http://localhost:8000/analytics/anomalies -Headers $headers
Invoke-RestMethod http://localhost:8000/analytics/subscriptions -Headers $headers
Invoke-RestMethod "http://localhost:8000/budgets/suggestions?months=3" -Headers $headers

$csv = @{ csv_text = "date,amount,description,type`n2026-12-01,250,Uber ride,expense" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/transactions/import -Headers $headers -ContentType application/json -Body $csv
Invoke-WebRequest "http://localhost:8000/reports/transactions.csv" -Headers $headers -OutFile transactions.csv

$sip = @{ monthly_investment = 10000; annual_return_rate = 12; years = 10 } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/calculators/sip -Headers $headers -ContentType application/json -Body $sip
$debt = @{ debts = @(@{ name = "Card"; balance = 50000; annual_interest_rate = 18; minimum_payment = 2000 }); extra_monthly_payment = 1000; strategy = "avalanche" } | ConvertTo-Json -Depth 5
Invoke-RestMethod -Method Post -Uri http://localhost:8000/calculators/debt-payoff -Headers $headers -ContentType application/json -Body $debt
```

In the app, the dashboard shows a financial-health ring, month-end forecast, flagged
anomalies and recurring payments; `/transactions` adds CSV import/export and an ML
category suggestion; `/budgets` offers one-click suggested limits; and `/planner`
hosts the SIP, debt-payoff and round-up calculators.

### Chatbot smoke test

```powershell
$ask = @{ question = "How much did I spend this month?" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/chat -Headers $headers -ContentType application/json -Body $ask
Invoke-RestMethod "http://localhost:8000/chat/history?limit=10" -Headers $headers
```

Answers are computed deterministically from the user's transactions, budgets and goals.
Ask *"How much will I spend by the end of the month?"* for a run-rate spending forecast
(month-to-date spend projected across the month, with projected net savings). Ask
*"What if I cut Food spending by 20%?"*, *"What if I save 5,000 more?"* or *"What if my
income increases by 10%?"* to simulate a change against the current period's verified totals.
Ask *"EMI for a 5 lakh loan at 9% for 5 years?"* for an instalment estimate, or *"Can I
afford a 15,000 purchase this month?"* to compare a purchase against your recorded surplus.
"Educational suggestions based on your records" (ask *"What should I do to improve my
finances?"*) derive from budget alerts, savings rate, top categories and goal pacing.
Off-topic, investment, tax, legal and medical questions are declined. If `LLM_API_KEY`,
`LLM_MODEL` and `LLM_BASE_URL` are set, the verified answer may be rephrased; otherwise the
deterministic answer is returned unchanged. Chat requests are throttled per user
(`429` with `Retry-After`). In the app, `/chat` shows the conversation with intent labels and
reloads private history on open.

### Automated backend tests

```powershell
cd backend
pip install -r requirements-dev.txt
pytest -q
```

Expected: `117 passed`. Tests use an isolated in-memory SQLite database with the LLM
disabled; PostgreSQL behaviour (migrations, transaction flows, dashboard aggregates,
budgets, goals, chatbot advice and rate limiting) was verified separately against a real
PostgreSQL 16 instance. CI runs the backend suite and the frontend production build on every
push and pull request (`.github/workflows/ci.yml`).

---

## Security notes

- Passwords will be hashed (Argon2/bcrypt); never stored in plain text.
- All data queries will be scoped to the authenticated user id.
- No real bank connections, PINs, OTPs or card security codes are handled.
- Financial recommendations are educational, not professional investment/tax/legal advice.

---

## Documentation

- `docs/architecture/ARCHITECTURE.md` — system architecture and component responsibilities.
