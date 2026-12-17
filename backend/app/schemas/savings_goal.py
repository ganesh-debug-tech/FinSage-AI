"""Savings goal request/response schemas."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.core.constants import DEFAULT_CURRENCY


def _clean_goal_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("goal_name cannot be empty")
    return cleaned


class SavingsGoalBase(BaseModel):
    goal_name: str = Field(min_length=1, max_length=100)
    target_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    current_amount: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=12, decimal_places=2
    )
    target_date: date

    @field_validator("goal_name")
    @classmethod
    def clean_goal_name(cls, value: str) -> str:
        return _clean_goal_name(value)


class SavingsGoalCreate(SavingsGoalBase):
    """Payload for creating a savings goal."""


class SavingsGoalUpdate(BaseModel):
    """Partial update; omitted or null fields are ignored."""

    goal_name: str | None = Field(default=None, min_length=1, max_length=100)
    target_amount: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    current_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )
    target_date: date | None = None

    @field_validator("goal_name")
    @classmethod
    def clean_goal_name(cls, value: str | None) -> str | None:
        return _clean_goal_name(value) if value is not None else None


class SavingsGoalResponse(BaseModel):
    id: int
    goal_name: str
    target_amount: float
    current_amount: float
    remaining_amount: float
    progress_percentage: float
    target_date: date
    days_remaining: int
    months_remaining: int
    suggested_monthly_savings: float
    status: str
    created_at: datetime


class SavingsGoalListResponse(BaseModel):
    currency: str = DEFAULT_CURRENCY
    items: list[SavingsGoalResponse]
    total_target: float
    total_saved: float
    overall_progress_percentage: float
