"""Shared enumerations for ORM models and schemas."""

from enum import Enum


class TransactionType(str, Enum):
    """Allowed transaction directions."""

    INCOME = "income"
    EXPENSE = "expense"
