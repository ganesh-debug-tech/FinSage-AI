"""Analytics endpoints: monthly series and category breakdowns."""

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DBSession
from app.models.enums import TransactionType
from app.schemas.analytics import CategoryBreakdownResponse, MonthlySeriesResponse
from app.schemas.insights import (
    AnomalyResponse,
    ExpenseForecastResponse,
    FinancialHealthResponse,
    SubscriptionResponse,
)
from app.services.analytics_service import (
    get_category_breakdown,
    get_monthly_series,
    resolve_period,
)
from app.services.insights_service import (
    get_anomalies,
    get_expense_forecast,
    get_financial_health,
    get_subscriptions,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/monthly",
    response_model=MonthlySeriesResponse,
    summary="Income/expense totals for the last N months",
)
def read_monthly(
    current_user: CurrentUser,
    db: DBSession,
    months: int = Query(default=6, ge=1, le=24),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> MonthlySeriesResponse:
    end_month, end_year = resolve_period(month, year)
    return get_monthly_series(
        db, current_user.id, months, end_month=end_month, end_year=end_year
    )


@router.get(
    "/categories",
    response_model=CategoryBreakdownResponse,
    summary="Category totals for a month and transaction type",
)
def read_category_breakdown(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    transaction_type: TransactionType = Query(default=TransactionType.EXPENSE),
) -> CategoryBreakdownResponse:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_category_breakdown(
        db,
        current_user.id,
        resolved_year,
        resolved_month,
        transaction_type,
    )


@router.get(
    "/forecast",
    response_model=ExpenseForecastResponse,
    summary="ML expense forecast for the next month",
)
def read_forecast(
    current_user: CurrentUser,
    db: DBSession,
    months: int = Query(default=6, ge=2, le=12),
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> ExpenseForecastResponse:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_expense_forecast(
        db, current_user.id, resolved_year, resolved_month, months
    )


@router.get(
    "/anomalies",
    response_model=AnomalyResponse,
    summary="Unusual expenses for a month (z-score based)",
)
def read_anomalies(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
    threshold: float = Query(default=2.0, ge=1.0, le=5.0),
) -> AnomalyResponse:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_anomalies(
        db, current_user.id, resolved_year, resolved_month, threshold
    )


@router.get(
    "/health",
    response_model=FinancialHealthResponse,
    summary="Financial health score with component breakdown",
)
def read_financial_health(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> FinancialHealthResponse:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_financial_health(
        db, current_user.id, resolved_year, resolved_month
    )


@router.get(
    "/subscriptions",
    response_model=SubscriptionResponse,
    summary="Detected recurring payments / subscriptions",
)
def read_subscriptions(
    current_user: CurrentUser,
    db: DBSession,
    lookback_days: int = Query(default=180, ge=30, le=730),
) -> SubscriptionResponse:
    return get_subscriptions(db, current_user.id, lookback_days)
