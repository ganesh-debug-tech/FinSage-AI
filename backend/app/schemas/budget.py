"""Budget request/response schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.core.constants import DEFAULT_CURRENCY


def _clean_category(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("category cannot be empty")
    return cleaned


class BudgetBase(BaseModel):
    category: str = Field(min_length=1, max_length=50)
    monthly_limit: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str) -> str:
        return _clean_category(value)


class BudgetCreate(BudgetBase):
    """Payload for creating a category budget."""


class BudgetUpdate(BaseModel):
    """Partial update; omitted or null fields are ignored."""

    category: str | None = Field(default=None, min_length=1, max_length=50)
    monthly_limit: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    month: int | None = Field(default=None, ge=1, le=12)
    year: int | None = Field(default=None, ge=2000, le=2100)

    @field_validator("category")
    @classmethod
    def clean_category(cls, value: str | None) -> str | None:
        return _clean_category(value) if value is not None else None


class BudgetResponse(BaseModel):
    id: int
    category: str
    monthly_limit: float
    month: int
    year: int
    spent: float
    remaining: float
    percentage_used: float
    status: str
    created_at: datetime


class BudgetListResponse(BaseModel):
    month: int
    year: int
    currency: str = DEFAULT_CURRENCY
    items: list[BudgetResponse]
    total_limit: float
    total_spent: float
    total_remaining: float
    overall_percentage_used: float


class BudgetSuggestionItem(BaseModel):
    category: str
    average_monthly_spend: float
    recommended_limit: float
    months_analyzed: int


class BudgetSuggestionsResponse(BaseModel):
    months: int
    currency: str = DEFAULT_CURRENCY
    items: list[BudgetSuggestionItem]
