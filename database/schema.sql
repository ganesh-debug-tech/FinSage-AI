-- ===========================================================================
-- FinSage AI - PostgreSQL schema (Phase 2)
-- Target: PostgreSQL 14+
--
-- Usage (after creating the role/database in init.sql):
--   psql -h localhost -U finsage -d finsage -f database/schema.sql
--
-- NOTE: Day-to-day schema changes are managed with Alembic
--       (backend/alembic). This file is the canonical DDL reference and a
--       convenient manual bootstrap for fresh databases.
-- ===========================================================================

BEGIN;

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(120) NOT NULL,
    email         VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

-- ---------------------------------------------------------------------------
-- transactions (income + expenses)
-- ---------------------------------------------------------------------------
CREATE TABLE transactions (
    id               SERIAL PRIMARY KEY,
    user_id          INTEGER       NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    amount           NUMERIC(12, 2) NOT NULL,
    transaction_type VARCHAR(10)   NOT NULL,
    category         VARCHAR(50)   NOT NULL,
    description      VARCHAR(255),
    transaction_date DATE          NOT NULL,
    created_at       TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT ck_transactions_amount_positive CHECK (amount > 0),
    CONSTRAINT ck_transactions_type_valid CHECK (transaction_type IN ('income', 'expense'))
);

CREATE INDEX ix_transactions_user_id       ON transactions (user_id);
CREATE INDEX ix_transactions_user_date     ON transactions (user_id, transaction_date);
CREATE INDEX ix_transactions_user_type     ON transactions (user_id, transaction_type);
CREATE INDEX ix_transactions_user_category ON transactions (user_id, category);

-- ---------------------------------------------------------------------------
-- budgets (monthly, category-wise limits)
-- ---------------------------------------------------------------------------
CREATE TABLE budgets (
    id            SERIAL PRIMARY KEY,
    user_id       INTEGER        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    category      VARCHAR(50)    NOT NULL,
    monthly_limit NUMERIC(12, 2) NOT NULL,
    month         SMALLINT       NOT NULL,
    year          SMALLINT       NOT NULL,
    created_at    TIMESTAMPTZ    NOT NULL DEFAULT now(),
    CONSTRAINT ck_budgets_limit_positive CHECK (monthly_limit > 0),
    CONSTRAINT ck_budgets_month_valid    CHECK (month BETWEEN 1 AND 12),
    CONSTRAINT ck_budgets_year_valid     CHECK (year BETWEEN 2000 AND 2100),
    CONSTRAINT uq_budgets_user_category_period UNIQUE (user_id, category, month, year)
);

CREATE INDEX ix_budgets_user_id     ON budgets (user_id);
CREATE INDEX ix_budgets_user_period ON budgets (user_id, year, month);

-- ---------------------------------------------------------------------------
-- savings_goals
-- ---------------------------------------------------------------------------
CREATE TABLE savings_goals (
    id             SERIAL PRIMARY KEY,
    user_id        INTEGER        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    goal_name      VARCHAR(100)   NOT NULL,
    target_amount  NUMERIC(12, 2) NOT NULL,
    current_amount NUMERIC(12, 2) NOT NULL DEFAULT 0,
    target_date    DATE           NOT NULL,
    created_at     TIMESTAMPTZ    NOT NULL DEFAULT now(),
    CONSTRAINT ck_savings_goals_target_positive    CHECK (target_amount > 0),
    CONSTRAINT ck_savings_goals_current_non_negative CHECK (current_amount >= 0)
);

CREATE INDEX ix_savings_goals_user_id           ON savings_goals (user_id);
CREATE INDEX ix_savings_goals_user_target_date  ON savings_goals (user_id, target_date);

-- ---------------------------------------------------------------------------
-- chat_history
-- ---------------------------------------------------------------------------
CREATE TABLE chat_history (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER     NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    message    TEXT        NOT NULL,
    response   TEXT        NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_chat_history_user_id      ON chat_history (user_id);
CREATE INDEX ix_chat_history_user_created ON chat_history (user_id, created_at);

-- ---------------------------------------------------------------------------
-- expense_categories (per-user custom categories)
-- ---------------------------------------------------------------------------
CREATE TABLE expense_categories (
    id            SERIAL PRIMARY KEY,
    user_id       INTEGER     NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    category_name VARCHAR(50) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_expense_categories_user_name UNIQUE (user_id, category_name)
);

CREATE INDEX ix_expense_categories_user_id ON expense_categories (user_id);

COMMIT;
