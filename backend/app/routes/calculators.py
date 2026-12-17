"""Educational finance calculators: SIP, debt payoff and round-up savings."""

from fastapi import APIRouter

from app.core.dependencies import CurrentUser
from app.schemas.calculator import (
    DebtPayoffRequest,
    DebtPayoffResponse,
    RoundUpRequest,
    RoundUpResponse,
    SipRequest,
    SipResponse,
)
from app.services.calculator_service import (
    calculate_debt_payoff,
    calculate_round_up,
    calculate_sip,
)

router = APIRouter(prefix="/calculators", tags=["Calculators"])


@router.post(
    "/sip",
    response_model=SipResponse,
    summary="Project the future value of a monthly SIP",
)
def sip(payload: SipRequest, _: CurrentUser) -> SipResponse:
    return calculate_sip(payload)


@router.post(
    "/debt-payoff",
    response_model=DebtPayoffResponse,
    summary="Simulate a snowball or avalanche debt payoff plan",
)
def debt_payoff(payload: DebtPayoffRequest, _: CurrentUser) -> DebtPayoffResponse:
    return calculate_debt_payoff(payload)


@router.post(
    "/round-up",
    response_model=RoundUpResponse,
    summary="Estimate savings from rounding up everyday expenses",
)
def round_up(payload: RoundUpRequest, _: CurrentUser) -> RoundUpResponse:
    return calculate_round_up(payload)
