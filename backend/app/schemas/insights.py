"""Schemas for AI insights: forecasts, anomalies, health score, subscriptions."""

from datetime import date

from pydantic import BaseModel

from app.core.constants import DEFAULT_CURRENCY
from app.schemas.analytics import MonthlyPoint


class ForecastCategory(BaseModel):
    category: str
    projected_amount: float
    history: list[float]


class ExpenseForecastResponse(BaseModel):
    month: int
    year: int
    currency: str = DEFAULT_CURRENCY
    projected_expenses: float
    projected_income: float
    projected_net_savings: float
    method: str
    history: list[MonthlyPoint]
    categories: list[ForecastCategory]


class AnomalyItem(BaseModel):
    transaction_id: int
    transaction_date: date
    description: str | None
    category: str
    amount: float
    baseline_average: float
    z_score: float
    reason: str


class AnomalyResponse(BaseModel):
    month: int
    year: int
    currency: str = DEFAULT_CURRENCY
    threshold: float
    items: list[AnomalyItem]
    message: str


class HealthComponent(BaseModel):
    label: str
    score: float
    max_score: float
    detail: str


class FinancialHealthResponse(BaseModel):
    month: int
    year: int
    score: float
    grade: str
    summary: str
    components: list[HealthComponent]


class SubscriptionItem(BaseModel):
    description: str
    category: str
    average_amount: float
    occurrences: int
    interval_days: int
    frequency: str
    last_date: date
    next_expected: date
    monthly_cost: float
    confidence: float


class SubscriptionResponse(BaseModel):
    currency: str = DEFAULT_CURRENCY
    monthly_total: float
    items: list[SubscriptionItem]
    message: str


class MonthlyReportResponse(BaseModel):
    month: int
    year: int
    currency: str = DEFAULT_CURRENCY
    summary_text: str
    total_income: float
    total_expenses: float
    net_savings: float
    savings_rate: float
    health_score: float
    health_grade: str
    projected_expenses: float
    top_category: str | None
