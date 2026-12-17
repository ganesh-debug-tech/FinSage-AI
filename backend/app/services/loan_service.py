"""Deterministic loan/EMI maths and amortisation schedule.

All figures are computed here in Python so the API and chatbot share a single
source of truth. Money is rounded to two decimal places; rounding differences
on the final instalment are absorbed by the last scheduled payment.
"""

from decimal import ROUND_HALF_UP, Decimal

from app.schemas.loan import (
    AmortizationEntry,
    LoanCalculationRequest,
    LoanCalculationResponse,
)

_CENTS = Decimal("0.01")


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(_CENTS, rounding=ROUND_HALF_UP)


def _to_float(value: Decimal) -> float:
    return float(_round_money(value))


def compute_emi(
    principal: Decimal, annual_interest_rate: Decimal, tenure_months: int
) -> Decimal:
    """Return the monthly EMI for a fixed-rate loan.

    EMI = P * r * (1 + r)^n / ((1 + r)^n - 1) where r is the monthly rate.
    With a zero interest rate the EMI is simply the principal split evenly.
    """
    if tenure_months <= 0:
        raise ValueError("tenure_months must be positive")

    monthly_rate = annual_interest_rate / Decimal("100") / Decimal("12")
    if monthly_rate == 0:
        return _round_money(principal / Decimal(tenure_months))

    growth = (Decimal("1") + monthly_rate) ** tenure_months
    emi = principal * monthly_rate * growth / (growth - Decimal("1"))
    return _round_money(emi)


def calculate_loan(payload: LoanCalculationRequest) -> LoanCalculationResponse:
    """Build the EMI summary and full amortisation schedule for a loan."""
    principal = payload.principal
    annual_rate = payload.annual_interest_rate
    tenure = payload.tenure_months

    monthly_rate = annual_rate / Decimal("100") / Decimal("12")
    emi = compute_emi(principal, annual_rate, tenure)

    schedule: list[AmortizationEntry] = []
    balance = principal
    total_interest = Decimal("0")
    total_payment = Decimal("0")

    for month in range(1, tenure + 1):
        opening_balance = balance
        interest = _round_money(balance * monthly_rate)

        if month == tenure:
            principal_component = balance
            payment = _round_money(principal_component + interest)
        else:
            payment = emi
            principal_component = _round_money(emi - interest)
            if principal_component < 0:
                principal_component = Decimal("0")

        closing_balance = balance - principal_component
        if closing_balance < 0:
            closing_balance = Decimal("0")
        closing_balance = _round_money(closing_balance)

        schedule.append(
            AmortizationEntry(
                month=month,
                opening_balance=_to_float(opening_balance),
                emi=_to_float(payment),
                interest=_to_float(interest),
                principal=_to_float(principal_component),
                closing_balance=_to_float(closing_balance),
            )
        )

        total_interest += interest
        total_payment += payment
        balance = closing_balance

    return LoanCalculationResponse(
        principal=_to_float(principal),
        annual_interest_rate=float(annual_rate),
        tenure_months=tenure,
        emi=_to_float(emi),
        total_interest=_to_float(total_interest),
        total_payment=_to_float(total_payment),
        amortization_schedule=schedule,
    )
