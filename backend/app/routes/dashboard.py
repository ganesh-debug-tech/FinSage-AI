"""Dashboard endpoints: current-month KPIs and chart data."""

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DBSession
from app.schemas.analytics import DashboardCharts, DashboardSummary
from app.services.analytics_service import get_charts, get_summary, resolve_period

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummary,
    summary="Month-to-date KPIs with previous-month comparison",
)
def read_summary(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> DashboardSummary:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_summary(db, current_user.id, resolved_year, resolved_month)


@router.get(
    "/charts",
    response_model=DashboardCharts,
    summary="Monthly trend and expense category mix",
)
def read_charts(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> DashboardCharts:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_charts(db, current_user.id, resolved_year, resolved_month)
