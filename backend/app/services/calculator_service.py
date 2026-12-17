"""Deterministic SIP, debt-payoff and round-up calculators.

All projection maths is educational and computed locally; nothing is stored and
no securities are recommended.
"""

from decimal import ROUND_HALF_UP, Decimal

from app.schemas.calculator import (
    DebtPayoffRequest,
    DebtPayoffResponse,
    PayoffMonth,
    RoundUpRequest,
    RoundUpResponse,
    SipRequest,
    SipResponse,
    SipYearPoint,
)

_MAX_MONTHS = 600


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _to_float(value: Decimal) -> float:
    return float(_round_money(value))


def _future_value(monthly: Decimal, monthly_rate: Decimal, months: int) -> Decimal:
    if months <= 0:
        return Decimal("0")
    if monthly_rate == 0:
        return monthly * Decimal(months)
    growth = (Decimal("1") + monthly_rate) ** months
    return monthly * (growth - Decimal("1")) / monthly_rate


def calculate_sip(payload: SipRequest) -> SipResponse:
    monthly_rate = payload.annual_return_rate / Decimal("100") / Decimal("12")
    total_months = payload.years * 12
    invested = payload.monthly_investment * Decimal(total_months)
    future_value = _future_value(payload.monthly_investment, monthly_rate, total_months)

    schedule = []
    for year in range(1, payload.years + 1):
        months = year * 12
        year_invested = payload.monthly_investment * Decimal(months)
        year_value = _future_value(payload.monthly_investment, monthly_rate, months)
        schedule.append(
            SipYearPoint(
                year=year,
                invested=_to_float(year_invested),
                value=_to_float(year_value),
            )
        )

    return SipResponse(
        monthly_investment=_to_float(payload.monthly_investment),
        annual_return_rate=float(payload.annual_return_rate),
        years=payload.years,
        invested=_to_float(invested),
        future_value=_to_float(future_value),
        estimated_gains=_to_float(future_value - invested),
        schedule=schedule,
    )


class _Debt:
    def __init__(self, name: str, balance: Decimal, rate: Decimal, minimum: Decimal):
        self.name = name
        self.balance = balance
        self.monthly_rate = rate / Decimal("100") / Decimal("12")
        self.minimum = minimum


def _strategy_order(debts: list[_Debt], strategy: str) -> list[_Debt]:
    if strategy == "snowball":
        return sorted(debts, key=lambda debt: debt.balance)
    return sorted(debts, key=lambda debt: debt.monthly_rate, reverse=True)


def calculate_debt_payoff(payload: DebtPayoffRequest) -> DebtPayoffResponse:
    debts = [
        _Debt(
            item.name,
            item.balance,
            item.annual_interest_rate,
            item.minimum_payment,
        )
        for item in payload.debts
    ]
    order = _strategy_order(debts, payload.strategy)
    extra = payload.extra_monthly_payment

    total_interest = Decimal("0")
    total_paid = Decimal("0")
    payoff_order: list[str] = []
    months: list[PayoffMonth] = []
    month_index = 0
    previous_balance = sum((debt.balance for debt in debts), Decimal("0"))

    while month_index < _MAX_MONTHS:
        active = [debt for debt in debts if debt.balance > 0]
        if not active:
            break

        month_index += 1
        month_interest = Decimal("0")
        for debt in active:
            interest = _round_money(debt.balance * debt.monthly_rate)
            debt.balance += interest
            month_interest += interest
        total_interest += month_interest

        budget = extra + sum((debt.minimum for debt in active), Decimal("0"))
        for debt in active:
            payment = min(debt.minimum, debt.balance)
            debt.balance -= payment
            budget -= payment
            total_paid += payment

        for debt in order:
            if budget <= 0:
                break
            if debt.balance <= 0:
                continue
            payment = min(budget, debt.balance)
            debt.balance -= payment
            budget -= payment
            total_paid += payment

        for debt in debts:
            if debt.balance <= 0 and debt.name not in payoff_order:
                payoff_order.append(debt.name)

        current_balance = sum(
            (debt.balance for debt in debts if debt.balance > 0), Decimal("0")
        )
        months.append(
            PayoffMonth(
                month=month_index,
                total_balance=_to_float(current_balance),
                total_interest=_to_float(total_interest),
            )
        )

        if current_balance >= previous_balance and current_balance > 0:
            break
        previous_balance = current_balance

    months_to_free = month_index if all(debt.balance <= 0 for debt in debts) else _MAX_MONTHS
    return DebtPayoffResponse(
        strategy=payload.strategy,
        months_to_debt_free=months_to_free,
        total_interest_paid=_to_float(total_interest),
        total_paid=_to_float(total_paid),
        extra_monthly_payment=_to_float(extra),
        payoff_order=payoff_order,
        months=months[:12],
        truncated=len(months) > 12,
    )


def calculate_round_up(payload: RoundUpRequest) -> RoundUpResponse:
    round_to = payload.round_to
    total_difference = Decimal("0")
    for amount in payload.transaction_amounts:
        steps = (amount / round_to).to_integral_value(rounding="ROUND_CEILING")
        rounded = steps * round_to
        total_difference += rounded - amount

    monthly_roundup = _round_money(total_difference)
    total_saved = _round_money(monthly_roundup * Decimal(payload.months))
    monthly_rate = payload.annual_return_rate / Decimal("100") / Decimal("12")
    projected = _future_value(monthly_roundup, monthly_rate, payload.months)

    return RoundUpResponse(
        monthly_roundup=_to_float(monthly_roundup),
        total_saved=_to_float(total_saved),
        projected_value=_to_float(projected),
        estimated_gains=_to_float(projected - total_saved),
        months=payload.months,
        round_to=_to_float(round_to),
    )
