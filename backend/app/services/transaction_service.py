"""User-scoped transaction CRUD, filtering and category resolution."""

from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.constants import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES
from app.models import ExpenseCategory, Transaction, TransactionType
from app.schemas.transaction import TransactionCreate, TransactionUpdate
from app.services.categorization import categorize_description


class InvalidCategoryError(Exception):
    """Raised when a supplied category is not valid for the transaction type."""

    def __init__(self, allowed: list[str]) -> None:
        self.allowed = allowed
        super().__init__("Invalid category")


class TransactionNotFoundError(Exception):
    """Raised when a transaction does not exist for the current user."""


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _expense_categories(db: Session, user_id: int) -> list[str]:
    names = db.scalars(
        select(ExpenseCategory.category_name)
        .where(ExpenseCategory.user_id == user_id)
        .order_by(ExpenseCategory.category_name)
    ).all()
    return list(names) if names else list(DEFAULT_EXPENSE_CATEGORIES)


def get_available_categories(db: Session, user_id: int) -> dict[str, list[str]]:
    """Return the categories a user can choose from."""
    return {
        "expense_categories": _expense_categories(db, user_id),
        "income_categories": list(DEFAULT_INCOME_CATEGORIES),
    }


def _allowed_categories(
    db: Session, user_id: int, transaction_type: TransactionType
) -> list[str]:
    if transaction_type == TransactionType.EXPENSE:
        return _expense_categories(db, user_id)
    return list(DEFAULT_INCOME_CATEGORIES)


def _resolve_category(
    db: Session,
    user_id: int,
    transaction_type: TransactionType,
    raw_category: str | None,
    description: str | None,
) -> str:
    """Validate a supplied category or auto-detect one from the description."""
    if raw_category is None:
        return categorize_description(transaction_type, description)

    allowed = _allowed_categories(db, user_id, transaction_type)
    lookup = {name.lower(): name for name in allowed}
    canonical = lookup.get(raw_category.strip().lower())
    if canonical is None:
        raise InvalidCategoryError(allowed)
    return canonical


def _build_conditions(
    user_id: int,
    start_date: date | None,
    end_date: date | None,
    category: str | None,
    transaction_type: TransactionType | None,
    search: str | None,
) -> list:
    conditions = [Transaction.user_id == user_id]

    if start_date is not None:
        conditions.append(Transaction.transaction_date >= start_date)
    if end_date is not None:
        conditions.append(Transaction.transaction_date <= end_date)
    if category:
        conditions.append(func.lower(Transaction.category) == category.strip().lower())
    if transaction_type is not None:
        conditions.append(Transaction.transaction_type == transaction_type)
    if search and search.strip():
        pattern = f"%{_escape_like(search.strip())}%"
        conditions.append(
            or_(
                Transaction.description.ilike(pattern, escape="\\"),
                Transaction.category.ilike(pattern, escape="\\"),
            )
        )
    return conditions


def list_transactions(
    db: Session,
    user_id: int,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    transaction_type: TransactionType | None = None,
    search: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Transaction], int]:
    """Return a page of the user's transactions plus the total matching count."""
    conditions = _build_conditions(
        user_id, start_date, end_date, category, transaction_type, search
    )

    items = list(
        db.scalars(
            select(Transaction)
            .where(*conditions)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    total = (
        db.scalar(select(func.count(Transaction.id)).where(*conditions)) or 0
    )
    return items, total


def get_transaction(db: Session, user_id: int, transaction_id: int) -> Transaction:
    transaction = db.scalar(
        select(Transaction).where(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id,
        )
    )
    if transaction is None:
        raise TransactionNotFoundError
    return transaction


def create_transaction(
    db: Session, user_id: int, payload: TransactionCreate
) -> Transaction:
    category = _resolve_category(
        db,
        user_id,
        payload.transaction_type,
        payload.category,
        payload.description,
    )
    transaction = Transaction(
        user_id=user_id,
        amount=payload.amount,
        transaction_type=payload.transaction_type,
        category=category,
        description=payload.description,
        transaction_date=payload.transaction_date,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction


def update_transaction(
    db: Session, user_id: int, transaction_id: int, payload: TransactionUpdate
) -> Transaction:
    transaction = get_transaction(db, user_id, transaction_id)
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return transaction

    new_type: TransactionType = data.get("transaction_type", transaction.transaction_type)
    new_description = data.get("description", transaction.description)

    if "amount" in data:
        transaction.amount = data["amount"]
    if "transaction_date" in data:
        transaction.transaction_date = data["transaction_date"]
    if "transaction_type" in data:
        transaction.transaction_type = data["transaction_type"]
    if "description" in data:
        transaction.description = data["description"]

    if "category" in data:
        transaction.category = _resolve_category(
            db, user_id, new_type, data["category"], new_description
        )
    elif "transaction_type" in data:
        allowed_lookup = {
            name.lower(): name
            for name in _allowed_categories(db, user_id, new_type)
        }
        if transaction.category.lower() not in allowed_lookup:
            transaction.category = categorize_description(new_type, new_description)

    db.commit()
    db.refresh(transaction)
    return transaction


def delete_transaction(db: Session, user_id: int, transaction_id: int) -> None:
    transaction = get_transaction(db, user_id, transaction_id)
    db.delete(transaction)
    db.commit()
