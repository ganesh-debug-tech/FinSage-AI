# Database setup (PostgreSQL)

FinSage AI targets **PostgreSQL 14+**. All tables are user-scoped through
`user_id` foreign keys with `ON DELETE CASCADE`.

## Option A - standard local install

1. Install PostgreSQL (Windows installer or your package manager) and start the service.
2. Create the role and database as the `postgres` superuser:

   ```powershell
   psql -h localhost -U postgres -f database/init.sql
   ```

   Edit `database/init.sql` first if you want a different password.

3. Apply the schema. Either use the SQL file:

   ```powershell
   psql -h localhost -U finsage -d finsage -f database/schema.sql
   ```

   or use Alembic (recommended, keeps a version history):

   ```powershell
   cd backend
   .\.venv\Scripts\Activate.ps1
   alembic upgrade head
   ```

4. Point `backend/.env` at the database:

   ```
   DATABASE_URL=postgresql+psycopg://finsage:finsage@localhost:5432/finsage
   ```

## Option B - managed PostgreSQL (deployment)

Create a PostgreSQL instance on your provider, then set `DATABASE_URL` (with the
provider's sslmode if required), e.g.:

```
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
```

Run `alembic upgrade head` once against the production database.

## Option C - portable dev cluster (no administrator rights)

If PostgreSQL is not installed and you cannot run an installer, a portable
PostgreSQL 16 binary bundle can be unpacked and run entirely as the current
user. This machine used it to verify Phase 2:

```powershell
$PG_BIN  = "C:\Users\Ganesh\AppData\Local\Temp\opencode\pg16\pgsql\bin"
$PG_DATA = "C:\Users\Ganesh\AppData\Local\Temp\opencode\pg16data"

# Start the server on port 5433 (returns immediately)
Start-Process -FilePath "$PG_BIN\postgres.exe" -ArgumentList "-D","$PG_DATA","-p","5433"

# Stop the server
& "$PG_BIN\pg_ctl.exe" -D $PG_DATA stop -m fast
```

The local `backend/.env` points at `postgresql+psycopg://finsage@127.0.0.1:5433/finsage`
(trust auth, no password). This cluster lives in the temp directory and is
**machine-specific** - for a durable setup use Option A or B. The binary bundle
is downloaded from
`https://get.enterprisedb.com/postgresql/postgresql-16.16-2-windows-x64-binaries.zip`.

## Tables

| Table | Purpose | Key constraints |
| ----- | ------- | --------------- |
| `users` | accounts | unique email, Argon2/bcrypt hash |
| `transactions` | income/expenses | amount > 0, type in (income, expense) |
| `budgets` | monthly category limits | unique (user, category, month, year) |
| `savings_goals` | goals and progress | target > 0, current >= 0 |
| `chat_history` | chatbot Q&A log | user-scoped |
| `expense_categories` | per-user custom categories | unique (user, name) |

## Notes

- Every finance query must filter by the authenticated `user_id`; never trust a
  `user_id` sent by the client.
- `database/schema.sql` is the canonical DDL reference; Alembic is the source of
  truth for incremental changes.
- Back up the database before running migrations in production.
