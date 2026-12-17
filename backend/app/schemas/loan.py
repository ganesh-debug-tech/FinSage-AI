"""Loan and EMI calculator request/response schemas."""

from decimal import Decimal

from pydantic import BaseModel, Field

from app.core.constants import DEFAULT_CURRENCY


class LoanCalculationRequest(BaseModel):
    """Inputs for a fixed-rate, fully-amortising loan.

    The EMI (Equated Monthly Instalment) is computed deterministically from the
    principal, annual interest rate and tenure in months.
    """

    principal: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    annual_interest_rate: Decimal = Field(
        ge=0, le=100, max_digits=6, decimal_places=3
    )
    tenure_months: int = Field(ge=1, le=600)


class AmortizationEntry(BaseModel):
    """One month of the repayment schedule."""

    month: int
    opening_balance: float
    emi: float
    interest: float
    principal: float
    closing_balance: float


class LoanCalculationResponse(BaseModel):
    """Computed loan metrics plus the full month-by-month schedule."""

    principal: float
    annual_interest_rate: float
    tenure_months: int
    emi: float
    total_interest: float
    total_payment: float
    currency: str = DEFAULT_CURRENCY
    amortization_schedule: list[AmortizationEntry]
