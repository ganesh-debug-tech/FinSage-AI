"""Schemas for the SIP, debt-payoff and round-up calculators."""

from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.core.constants import DEFAULT_CURRENCY


class SipRequest(BaseModel):
    monthly_investment: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    annual_return_rate: Decimal = Field(ge=0, le=100, max_digits=6, decimal_places=3)
    years: int = Field(ge=1, le=50)


class SipYearPoint(BaseModel):
    year: int
    invested: float
    value: float


class SipResponse(BaseModel):
    monthly_investment: float
    annual_return_rate: float
    years: int
    invested: float
    future_value: float
    estimated_gains: float
    currency: str = DEFAULT_CURRENCY
    schedule: list[SipYearPoint]


class DebtItem(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    balance: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    annual_interest_rate: Decimal = Field(
        ge=0, le=100, max_digits=6, decimal_places=3
    )
    minimum_payment: Decimal = Field(gt=0, max_digits=14, decimal_places=2)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("name cannot be empty")
        return cleaned


class DebtPayoffRequest(BaseModel):
    debts: list[DebtItem] = Field(min_length=1, max_length=20)
    extra_monthly_payment: Decimal = Field(
        default=Decimal("0"), ge=0, max_digits=14, decimal_places=2
    )
    strategy: str = Field(default="avalanche")

    @field_validator("strategy")
    @classmethod
    def clean_strategy(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in {"snowball", "avalanche"}:
            raise ValueError("strategy must be 'snowball' or 'avalanche'")
        return cleaned


class PayoffMonth(BaseModel):
    month: int
    total_balance: float
    total_interest: float


class DebtPayoffResponse(BaseModel):
    strategy: str
    months_to_debt_free: int
    total_interest_paid: float
    total_paid: float
    extra_monthly_payment: float
    payoff_order: list[str]
    months: list[PayoffMonth]
    truncated: bool


class RoundUpRequest(BaseModel):
    transaction_amounts: list[Decimal] = Field(min_length=1, max_length=500)
    months: int = Field(default=12, ge=1, le=120)
    round_to: Decimal = Field(default=Decimal("10"), gt=0, max_digits=8, decimal_places=2)
    annual_return_rate: Decimal = Field(
        default=Decimal("0"), ge=0, le=100, max_digits=6, decimal_places=3
    )

    @field_validator("transaction_amounts")
    @classmethod
    def positive_amounts(cls, values: list[Decimal]) -> list[Decimal]:
        if any(value <= 0 for value in values):
            raise ValueError("transaction amounts must be positive")
        return values


class RoundUpResponse(BaseModel):
    monthly_roundup: float
    total_saved: float
    projected_value: float
    estimated_gains: float
    months: int
    round_to: float
    currency: str = DEFAULT_CURRENCY
