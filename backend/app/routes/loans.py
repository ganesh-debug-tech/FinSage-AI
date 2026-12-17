"""Loan and EMI calculator endpoints."""

from fastapi import APIRouter

from app.core.dependencies import CurrentUser
from app.schemas.loan import LoanCalculationRequest, LoanCalculationResponse
from app.services.loan_service import calculate_loan

router = APIRouter(prefix="/loans", tags=["Loans"])


@router.post(
    "/emi",
    response_model=LoanCalculationResponse,
    summary="Calculate EMI and amortisation schedule for a loan",
)
def calculate_emi(
    payload: LoanCalculationRequest, _: CurrentUser
) -> LoanCalculationResponse:
    """Return the EMI, totals and month-by-month repayment schedule.

    The calculation is deterministic and stateless; nothing is stored. Requires
    authentication so the calculator sits behind the same protected shell as the
    rest of the application.
    """
    return calculate_loan(payload)
