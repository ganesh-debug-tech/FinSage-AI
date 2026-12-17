"""Dashboard and analytics response schemas."""

from pydantic import BaseModel

from app.core.constants import DEFAULT_CURRENCY
from app.models.enums import TransactionType


class PeriodTotals(BaseModel):
    """Aggregated income/expense figures for a single calendar month."""

    month: int
    year: int
    total_income: float
    total_expenses: float
    net_savings: float
    savings_rate: float
    transaction_count: int


class MetricChange(BaseModel):
    """Absolute and percentage movement between two periods."""

    amount: float
    percentage: float | None


class CategoryBreakdownItem(BaseModel):
    category: str
    amount: float
    percentage: float
    transaction_count: int


class DashboardSummary(BaseModel):
    month: int
    year: int
    currency: str = DEFAULT_CURRENCY
    total_income: float
    total_expenses: float
    net_savings: float
    savings_rate: float
    transaction_count: int
    previous_month: PeriodTotals
    income_change: MetricChange
    expense_change: MetricChange
    top_expense_category: CategoryBreakdownItem | None


class MonthlyPoint(BaseModel):
    month: int
    year: int
    label: str
    total_income: float
    total_expenses: float
    net_savings: float


class MonthlySeriesResponse(BaseModel):
    end_month: int
    end_year: int
    points: list[MonthlyPoint]


class CategoryBreakdownResponse(BaseModel):
    month: int
    year: int
    transaction_type: TransactionType
    total: float
    items: list[CategoryBreakdownItem]


class DashboardCharts(BaseModel):
    month: int
    year: int
    currency: str = DEFAULT_CURRENCY
    monthly_trend: list[MonthlyPoint]
    category_breakdown: list[CategoryBreakdownItem]
    total_expenses: float
