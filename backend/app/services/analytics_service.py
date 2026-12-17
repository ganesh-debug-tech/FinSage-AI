"""User-scoped dashboard and analytics aggregations.

All figures are computed with SQLAlchemy SUM/COUNT queries filtered by the
authenticated user id. The LLM (Phase 7) will only ever explain these verified
values; it never computes them itself.
"""

from calendar import month_abbr
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Transaction, TransactionType
from app.schemas.analytics import (
    CategoryBreakdownItem,
    CategoryBreakdownResponse,
    DashboardCharts,
    DashboardSummary,
    MetricChange,
    MonthlyPoint,
    MonthlySeriesResponse,
    PeriodTotals,
)


def _to_decimal(value: object) -> Decimal:
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _round(value: Decimal, places: str = "0.1") -> float:
    return float(value.quantize(Decimal(places), rounding=ROUND_HALF_UP))


def shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Return ``(year, month)`` shifted by ``delta`` months (delta may be negative)."""
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def resolve_period(month: int | None, year: int | None) -> tuple[int, int]:
    """Fall back to the current calendar month for omitted query parameters."""
    today = date.today()
    return (month if month is not None else today.month, year if year is not None else today.year)


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _period_totals(db: Session, user_id: int, year: int, month: int) -> PeriodTotals:
    start, end = _month_bounds(year, month)
    row = db.execute(
        select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            Transaction.transaction_type == TransactionType.INCOME,
                            Transaction.amount,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            Transaction.transaction_type == TransactionType.EXPENSE,
                            Transaction.amount,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.count(Transaction.id),
        ).where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
        )
    ).one()

    income = _to_decimal(row[0])
    expenses = _to_decimal(row[1])
    net = income - expenses
    savings_rate = (
        _round(net / income * Decimal("100")) if income > 0 else 0.0
    )

    return PeriodTotals(
        month=month,
        year=year,
        total_income=_round(income, "0.01"),
        total_expenses=_round(expenses, "0.01"),
        net_savings=_round(net, "0.01"),
        savings_rate=savings_rate,
        transaction_count=int(row[2] or 0),
    )


def _change(current: float, previous: float) -> MetricChange:
    difference = current - previous
    percentage = None
    if previous != 0:
        percentage = round(difference / previous * 100, 1)
    return MetricChange(amount=round(difference, 2), percentage=percentage)


def _category_rows(
    db: Session,
    user_id: int,
    start: date,
    end: date,
    transaction_type: TransactionType,
) -> list[tuple[str, object, object]]:
    rows = db.execute(
        select(
            Transaction.category,
            func.coalesce(func.sum(Transaction.amount), 0),
            func.count(Transaction.id),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date < end,
            Transaction.transaction_type == transaction_type,
        )
        .group_by(Transaction.category)
        .order_by(func.sum(Transaction.amount).desc(), Transaction.category.asc())
    ).all()
    return [(row[0], row[1], row[2]) for row in rows]


def _category_items(
    rows: list[tuple[str, object, object]],
) -> tuple[list[CategoryBreakdownItem], float]:
    amounts = [(category, _to_decimal(amount), int(count)) for category, amount, count in rows]
    total = sum((amount for _, amount, _ in amounts), Decimal("0"))
    items = [
        CategoryBreakdownItem(
            category=category,
            amount=_round(amount, "0.01"),
            percentage=_round(amount / total * Decimal("100")) if total > 0 else 0.0,
            transaction_count=count,
        )
        for category, amount, count in amounts
    ]
    return items, _round(total, "0.01")


def get_category_breakdown(
    db: Session,
    user_id: int,
    year: int,
    month: int,
    transaction_type: TransactionType = TransactionType.EXPENSE,
) -> CategoryBreakdownResponse:
    start, end = _month_bounds(year, month)
    items, total = _category_items(
        _category_rows(db, user_id, start, end, transaction_type)
    )
    return CategoryBreakdownResponse(
        month=month,
        year=year,
        transaction_type=transaction_type,
        total=total,
        items=items,
    )


def get_summary(
    db: Session, user_id: int, year: int, month: int
) -> DashboardSummary:
    current = _period_totals(db, user_id, year, month)
    previous_year, previous_month = shift_month(year, month, -1)
    previous = _period_totals(db, user_id, previous_year, previous_month)

    start, end = _month_bounds(year, month)
    expense_items, _ = _category_items(
        _category_rows(db, user_id, start, end, TransactionType.EXPENSE)
    )
    top_category = expense_items[0] if expense_items else None

    return DashboardSummary(
        month=month,
        year=year,
        total_income=current.total_income,
        total_expenses=current.total_expenses,
        net_savings=current.net_savings,
        savings_rate=current.savings_rate,
        transaction_count=current.transaction_count,
        previous_month=previous,
        income_change=_change(current.total_income, previous.total_income),
        expense_change=_change(current.total_expenses, previous.total_expenses),
        top_expense_category=top_category,
    )


def get_monthly_series(
    db: Session,
    user_id: int,
    months: int,
    end_month: int,
    end_year: int,
) -> MonthlySeriesResponse:
    points: list[MonthlyPoint] = []
    for offset in range(months - 1, -1, -1):
        year, month = shift_month(end_year, end_month, -offset)
        totals = _period_totals(db, user_id, year, month)
        points.append(
            MonthlyPoint(
                month=month,
                year=year,
                label=f"{month_abbr[month]} {year}",
                total_income=totals.total_income,
                total_expenses=totals.total_expenses,
                net_savings=totals.net_savings,
            )
        )
    return MonthlySeriesResponse(
        end_month=end_month, end_year=end_year, points=points
    )


def get_charts(
    db: Session, user_id: int, year: int, month: int
) -> DashboardCharts:
    trend = get_monthly_series(db, user_id, 6, end_month=month, end_year=year)
    breakdown = get_category_breakdown(
        db, user_id, year, month, TransactionType.EXPENSE
    )
    return DashboardCharts(
        month=month,
        year=year,
        monthly_trend=trend.points,
        category_breakdown=breakdown.items,
        total_expenses=breakdown.total,
    )
