"""Report exports and deterministic monthly summaries."""

import csv
import io
from datetime import date

from fastapi import APIRouter, Query, Response

from app.core.dependencies import CurrentUser, DBSession
from app.schemas.insights import MonthlyReportResponse
from app.services.analytics_service import resolve_period
from app.services.insights_service import get_monthly_report
from app.services.transaction_service import list_transactions

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get(
    "/transactions.csv",
    summary="Export the current user's transactions as CSV",
    response_class=Response,
)
def export_transactions_csv(
    current_user: CurrentUser,
    db: DBSession,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
) -> Response:
    items, _ = list_transactions(
        db,
        current_user.id,
        start_date=start_date,
        end_date=end_date,
        limit=100_000,
        offset=0,
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["id", "date", "type", "category", "description", "amount"]
    )
    for item in reversed(items):
        writer.writerow(
            [
                item.id,
                item.transaction_date.isoformat(),
                item.transaction_type.value,
                item.category,
                item.description or "",
                f"{float(item.amount):.2f}",
            ]
        )

    filename = f"finsage-transactions-{date.today().isoformat()}.csv"
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/monthly",
    response_model=MonthlyReportResponse,
    summary="Deterministic monthly summary with KPIs, forecast and health score",
)
def read_monthly_report(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> MonthlyReportResponse:
    resolved_month, resolved_year = resolve_period(month, year)
    return get_monthly_report(db, current_user.id, resolved_year, resolved_month)
