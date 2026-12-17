"""User-scoped monthly budgets with live spending comparisons."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Budget, Transaction, TransactionType
from app.schemas.budget import (
    BudgetCreate,
    BudgetListResponse,
    BudgetResponse,
    BudgetSuggestionItem,
    BudgetSuggestionsResponse,
    BudgetUpdate,
)
from app.services.transaction_service import get_available_categories


class InvalidBudgetCategoryError(Exception):
    """Raised when a category is not one of the user's expense categories."""

    def __init__(self, allowed: list[str]) -> None:
        self.allowed = allowed
        super().__init__("Invalid category")


class DuplicateBudgetError(Exception):
    """Raised when a budget already exists for the category and period."""


class BudgetNotFoundError(Exception):
    """Raised when a budget does not exist for the current user."""


def _to_decimal(value: object) -> Decimal:
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _money(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _percentage(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _canonical_category(db: Session, user_id: int, raw_category: str) -> str:
    allowed = get_available_categories(db, user_id)["expense_categories"]
    lookup = {name.lower(): name for name in allowed}
    canonical = lookup.get(raw_category.strip().lower())
    if canonical is None:
        raise InvalidBudgetCategoryError(allowed)
    return canonical


def _spending_by_category(
    db: Session, user_id: int, year: int, month: int
) -> dict[str, Decimal]:
    start, end = _month_bounds(year, month)
    rows = db.execute(
        select(
            Transaction.category,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(Transaction.category)
    ).all()
    return {category: _to_decimal(amount) for category, amount in rows}


def _status(percentage_used: float) -> str:
    if percentage_used >= 100:
        return "exceeded"
    if percentage_used >= 80:
        return "warning"
    return "ok"


def _build_response(budget: Budget, spent: Decimal) -> BudgetResponse:
    limit = _to_decimal(budget.monthly_limit)
    percentage_used = _percentage(spent / limit * Decimal("100")) if limit > 0 else 0.0
    return BudgetResponse(
        id=budget.id,
        category=budget.category,
        monthly_limit=_money(limit),
        month=budget.month,
        year=budget.year,
        spent=_money(spent),
        remaining=_money(limit - spent),
        percentage_used=percentage_used,
        status=_status(percentage_used),
        created_at=budget.created_at,
    )


def _ensure_unique(
    db: Session,
    user_id: int,
    category: str,
    month: int,
    year: int,
    exclude_id: int | None = None,
) -> None:
    conditions = [
        Budget.user_id == user_id,
        func.lower(Budget.category) == category.lower(),
        Budget.month == month,
        Budget.year == year,
    ]
    if exclude_id is not None:
        conditions.append(Budget.id != exclude_id)
    if db.scalar(select(Budget.id).where(*conditions)) is not None:
        raise DuplicateBudgetError


def list_budgets(
    db: Session, user_id: int, year: int, month: int
) -> BudgetListResponse:
    budgets = list(
        db.scalars(
            select(Budget)
            .where(
                Budget.user_id == user_id,
                Budget.year == year,
                Budget.month == month,
            )
            .order_by(Budget.category)
        ).all()
    )
    spending = _spending_by_category(db, user_id, year, month)
    items = [
        _build_response(budget, spending.get(budget.category, Decimal("0")))
        for budget in budgets
    ]

    total_limit = sum((item.monthly_limit for item in items), 0.0)
    total_spent = sum((item.spent for item in items), 0.0)
    total_remaining = sum((item.remaining for item in items), 0.0)
    overall = (
        round(total_spent / total_limit * 100, 1) if total_limit > 0 else 0.0
    )

    return BudgetListResponse(
        month=month,
        year=year,
        items=items,
        total_limit=round(total_limit, 2),
        total_spent=round(total_spent, 2),
        total_remaining=round(total_remaining, 2),
        overall_percentage_used=overall,
    )


def suggest_budgets(
    db: Session, user_id: int, months: int = 3, today: date | None = None
) -> BudgetSuggestionsResponse:
    """Recommend monthly limits from recent category spending averages."""
    reference = today or date.today()
    index = reference.year * 12 + (reference.month - 1) - (months - 1)
    start = date(index // 12, index % 12 + 1, 1)
    next_month_index = reference.year * 12 + reference.month
    end = date(next_month_index // 12, next_month_index % 12 + 1, 1)

    rows = db.execute(
        select(
            Transaction.category,
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == TransactionType.EXPENSE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
        .group_by(Transaction.category)
    ).all()

    items = []
    for category, total in rows:
        total_decimal = _to_decimal(total)
        average = total_decimal / Decimal(months)
        recommended = (
            (average * Decimal("1.05")) / Decimal("100")
        ).to_integral_value(rounding="ROUND_CEILING") * Decimal("100")
        if recommended <= 0:
            recommended = Decimal("100")
        items.append(
            BudgetSuggestionItem(
                category=category,
                average_monthly_spend=_money(average),
                recommended_limit=_money(recommended),
                months_analyzed=months,
            )
        )

    items.sort(key=lambda item: item.average_monthly_spend, reverse=True)
    return BudgetSuggestionsResponse(months=months, items=items)


def get_budget(db: Session, user_id: int, budget_id: int) -> BudgetResponse:
    budget = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
    )
    if budget is None:
        raise BudgetNotFoundError
    spending = _spending_by_category(db, user_id, budget.year, budget.month)
    return _build_response(budget, spending.get(budget.category, Decimal("0")))


def create_budget(
    db: Session, user_id: int, payload: BudgetCreate
) -> BudgetResponse:
    category = _canonical_category(db, user_id, payload.category)
    _ensure_unique(db, user_id, category, payload.month, payload.year)

    budget = Budget(
        user_id=user_id,
        category=category,
        monthly_limit=payload.monthly_limit,
        month=payload.month,
        year=payload.year,
    )
    db.add(budget)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DuplicateBudgetError from None
    db.refresh(budget)
    spending = _spending_by_category(db, user_id, budget.year, budget.month)
    return _build_response(budget, spending.get(budget.category, Decimal("0")))


def update_budget(
    db: Session, user_id: int, budget_id: int, payload: BudgetUpdate
) -> BudgetResponse:
    budget = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
    )
    if budget is None:
        raise BudgetNotFoundError

    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    if data:
        category = budget.category
        if "category" in data:
            category = _canonical_category(db, user_id, data["category"])
        month = data.get("month", budget.month)
        year = data.get("year", budget.year)

        _ensure_unique(db, user_id, category, month, year, exclude_id=budget.id)

        budget.category = category
        budget.month = month
        budget.year = year
        if "monthly_limit" in data:
            budget.monthly_limit = data["monthly_limit"]

        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise DuplicateBudgetError from None
        db.refresh(budget)

    spending = _spending_by_category(db, user_id, budget.year, budget.month)
    return _build_response(budget, spending.get(budget.category, Decimal("0")))


def delete_budget(db: Session, user_id: int, budget_id: int) -> None:
    budget = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
    )
    if budget is None:
        raise BudgetNotFoundError
    db.delete(budget)
    db.commit()
