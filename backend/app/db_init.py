"""Create tables directly from ORM metadata.

This is a development convenience for a fresh database. Production and
day-to-day schema changes should use Alembic migrations:

    alembic upgrade head

Usage:
    python -m app.db_init
"""

from app.database import Base, engine
from app.models import (  # noqa: F401 - imported to register metadata
    Budget,
    ChatHistory,
    ExpenseCategory,
    SavingsGoal,
    Transaction,
    User,
)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    tables = ", ".join(sorted(Base.metadata.tables))
    print(f"Database ready. Tables: {tables}")


if __name__ == "__main__":
    init_db()
