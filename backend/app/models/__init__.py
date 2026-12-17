"""SQLAlchemy ORM models.

Importing this package registers every model on ``Base.metadata`` so that
Alembic autogeneration and ``Base.metadata.create_all()`` see all tables.
"""

from app.models.budget import Budget
from app.models.chat_history import ChatHistory
from app.models.enums import TransactionType
from app.models.expense_category import ExpenseCategory
from app.models.savings_goal import SavingsGoal
from app.models.transaction import Transaction
from app.models.user import User

__all__ = [
    "Budget",
    "ChatHistory",
    "ExpenseCategory",
    "SavingsGoal",
    "Transaction",
    "TransactionType",
    "User",
]
