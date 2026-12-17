"""Verified finance tools used by the chatbot.

Each tool computes its answer with deterministic SQLAlchemy aggregates scoped to
the authenticated user. The optional LLM only rephrases these answers.
"""

from calendar import month_name
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.chatbot.intents import Intent
from app.chatbot.periods import Period
from app.core.constants import DEFAULT_CURRENCY_SYMBOL
from app.models import Transaction, TransactionType
from app.schemas.loan import LoanCalculationRequest
from app.services.analytics_service import resolve_period
from app.services.budget_service import list_budgets
from app.services.loan_service import calculate_loan
from app.services.savings_goal_service import list_goals
from app.services.transaction_service import list_transactions


@dataclass
class ToolResult:
    intent: str
    answer: str
    facts: dict[str, Any] = field(default_factory=dict)


def _to_decimal(value: object) -> Decimal:
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _money(value: object) -> str:
    return f"{DEFAULT_CURRENCY_SYMBOL}{float(_to_decimal(value)):,.2f}"


def _percentage(part: Decimal, whole: Decimal) -> float:
    if whole <= 0:
        return 0.0
    value = part / whole * Decimal("100")
    return float(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _date_conditions(user_id: int, period: Period) -> list:
    conditions = [Transaction.user_id == user_id]
    if period.start is not None:
        conditions.append(Transaction.transaction_date >= period.start)
    if period.end is not None:
        conditions.append(Transaction.transaction_date < period.end)
    return conditions


def _totals(
    db: Session, user_id: int, period: Period, transaction_type: TransactionType
) -> tuple[Decimal, int]:
    conditions = _date_conditions(user_id, period)
    conditions.append(Transaction.transaction_type == transaction_type)
    row = db.execute(
        select(
            func.coalesce(func.sum(Transaction.amount), 0),
            func.count(Transaction.id),
        ).where(*conditions)
    ).one()
    return _to_decimal(row[0]), int(row[1] or 0)


def _category_rows(
    db: Session, user_id: int, period: Period, transaction_type: TransactionType
) -> list[tuple[str, Decimal, int]]:
    conditions = _date_conditions(user_id, period)
    conditions.append(Transaction.transaction_type == transaction_type)
    rows = db.execute(
        select(
            Transaction.category,
            func.coalesce(func.sum(Transaction.amount), 0),
            func.count(Transaction.id),
        )
        .where(*conditions)
        .group_by(Transaction.category)
        .order_by(func.sum(Transaction.amount).desc(), Transaction.category.asc())
    ).all()
    return [(row[0], _to_decimal(row[1]), int(row[2] or 0)) for row in rows]


def _plural(count: int, singular: str, plural: str | None = None) -> str:
    return singular if count == 1 else (plural or f"{singular}s")


# --- Tool handlers --------------------------------------------------------


def _spending_total(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    total, count = _totals(db, user_id, period, TransactionType.EXPENSE)
    if count == 0:
        return ToolResult(
            "spending_total",
            f"{period.label}, you have no recorded expenses yet.",
            {"period": period.label, "total_expenses": 0.0, "transaction_count": 0},
        )

    rows = _category_rows(db, user_id, period, TransactionType.EXPENSE)
    top_category, top_amount, _ = rows[0]
    share = _percentage(top_amount, total)
    answer = (
        f"{period.label}, you spent {_money(total)} across {count} "
        f"{_plural(count, 'expense')}. Your biggest category was {top_category} at "
        f"{_money(top_amount)} ({share:.1f}% of expenses)."
    )
    return ToolResult(
        "spending_total",
        answer,
        {
            "period": period.label,
            "total_expenses": float(total),
            "transaction_count": count,
            "top_category": {"category": top_category, "amount": float(top_amount)},
        },
    )


def _category_spending(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    rows = _category_rows(db, user_id, period, TransactionType.EXPENSE)
    total = sum((amount for _, amount, _ in rows), Decimal("0"))

    if not rows:
        return ToolResult(
            "category_spending",
            f"{period.label}, you have no recorded expenses yet.",
            {"period": period.label, "total_expenses": 0.0, "categories": []},
        )

    facts = {
        "period": period.label,
        "total_expenses": float(total),
        "categories": [
            {
                "category": category,
                "amount": float(amount),
                "percentage": _percentage(amount, total),
                "transaction_count": count,
            }
            for category, amount, count in rows
        ],
    }

    if intent.category:
        match = next(
            (
                (category, amount, count)
                for category, amount, count in rows
                if category.lower() == intent.category.lower()
            ),
            None,
        )
        if match is None:
            answer = (
                f"{period.label}, you have no recorded {intent.category} expenses."
            )
        else:
            category, amount, count = match
            answer = (
                f"{period.label}, you spent {_money(amount)} on {category} across "
                f"{count} {_plural(count, 'transaction')} — "
                f"{_percentage(amount, total):.1f}% of your {_money(total)} expenses."
            )
        return ToolResult("category_spending", answer, facts)

    top_category, top_amount, _ = rows[0]
    parts = ", ".join(
        f"{category} {_money(amount)} ({_percentage(amount, total):.1f}%)"
        for category, amount, _ in rows[:5]
    )
    remainder = "" if len(rows) <= 5 else f", plus {len(rows) - 5} more categories"
    answer = (
        f"{period.label}, your biggest expense category was {top_category} at "
        f"{_money(top_amount)} ({_percentage(top_amount, total):.1f}% of expenses). "
        f"Breakdown: {parts}{remainder}."
    )
    return ToolResult("category_spending", answer, facts)


def _income_total(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    total, count = _totals(db, user_id, period, TransactionType.INCOME)
    if count == 0:
        return ToolResult(
            "income_total",
            f"{period.label}, you have no recorded income yet.",
            {"period": period.label, "total_income": 0.0, "transaction_count": 0},
        )
    answer = (
        f"{period.label}, you earned {_money(total)} across {count} "
        f"{_plural(count, 'income transaction')}."
    )
    return ToolResult(
        "income_total",
        answer,
        {
            "period": period.label,
            "total_income": float(total),
            "transaction_count": count,
        },
    )


def _balance(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    income, income_count = _totals(db, user_id, period, TransactionType.INCOME)
    expenses, expense_count = _totals(db, user_id, period, TransactionType.EXPENSE)
    net = income - expenses
    rate = _percentage(net, income) if income > 0 else 0.0

    if income_count == 0 and expense_count == 0:
        answer = f"{period.label}, there are no income or expense records yet."
    else:
        answer = (
            f"{period.label}, your income was {_money(income)} and expenses were "
            f"{_money(expenses)}, leaving net savings of {_money(net)}"
        )
        answer += f" (savings rate {rate:.1f}%)." if income > 0 else "."

    return ToolResult(
        "balance",
        answer,
        {
            "period": period.label,
            "total_income": float(income),
            "total_expenses": float(expenses),
            "net_savings": float(net),
            "savings_rate": rate,
        },
    )


def _overview(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    income, _ = _totals(db, user_id, period, TransactionType.INCOME)
    expenses, count = _totals(db, user_id, period, TransactionType.EXPENSE)
    net = income - expenses
    rate = _percentage(net, income) if income > 0 else 0.0
    rows = _category_rows(db, user_id, period, TransactionType.EXPENSE)

    if count == 0 and income == 0:
        answer = f"{period.label}, there are no records to summarise yet."
    else:
        answer = (
            f"{period.label}, income was {_money(income)}, expenses were "
            f"{_money(expenses)}, and net savings was {_money(net)} "
            f"(savings rate {rate:.1f}%)."
        )
        if rows:
            top_category, top_amount, _ = rows[0]
            answer += (
                f" Your top category was {top_category} at {_money(top_amount)} "
                f"({_percentage(top_amount, expenses):.1f}% of expenses)."
            )

    return ToolResult(
        "overview",
        answer,
        {
            "period": period.label,
            "total_income": float(income),
            "total_expenses": float(expenses),
            "net_savings": float(net),
            "savings_rate": rate,
            "transaction_count": count,
        },
    )


def _budget_status(db: Session, user_id: int, intent: Intent) -> ToolResult:
    month, year = intent.period.month, intent.period.year
    if month is None or year is None:
        month, year = resolve_period(None, None)
    label = f"{month_name[month]} {year}"
    data = list_budgets(db, user_id, year, month)

    if not data.items:
        answer = (
            f"You have no budgets set for {label}. Create category budgets on the "
            "Budgets page to track your limits."
        )
    else:
        states = {"ok": "on track", "warning": "near limit", "exceeded": "over budget"}
        parts = [
            (
                f"{item.category}: {_money(item.spent)} of "
                f"{_money(item.monthly_limit)} used ({item.percentage_used:.1f}%, "
                f"{states.get(item.status, item.status)})"
            )
            for item in data.items
        ]
        answer = (
            f"Budget check for {label}: "
            + "; ".join(parts)
            + f". Overall you have used {data.overall_percentage_used:.1f}% of your total limit."
        )

    return ToolResult(
        "budget_status",
        answer,
        {
            "period": label,
            "total_limit": data.total_limit,
            "total_spent": data.total_spent,
            "overall_percentage_used": data.overall_percentage_used,
            "budgets": [
                {
                    "category": item.category,
                    "monthly_limit": item.monthly_limit,
                    "spent": item.spent,
                    "percentage_used": item.percentage_used,
                    "status": item.status,
                }
                for item in data.items
            ],
        },
    )


def _goal_progress(db: Session, user_id: int, intent: Intent) -> ToolResult:
    data = list_goals(db, user_id)
    if not data.items:
        answer = (
            "You have not created any savings goals yet. Add one on the Savings goals "
            "page to start tracking progress."
        )
    else:
        parts = []
        for goal in data.items:
            if goal.status == "completed":
                detail = "completed"
            elif goal.status == "overdue":
                detail = f"overdue by {abs(goal.days_remaining)} days"
            else:
                detail = (
                    f"{goal.days_remaining} days left, suggested "
                    f"{_money(goal.suggested_monthly_savings)} per month"
                )
            parts.append(
                f"{goal.goal_name}: {_money(goal.current_amount)} of "
                f"{_money(goal.target_amount)} ({goal.progress_percentage:.1f}% "
                f"complete, {detail})"
            )
        answer = (
            f"You have {len(data.items)} "
            f"{_plural(len(data.items), 'savings goal')}: "
            + "; ".join(parts)
            + f". Overall progress is {data.overall_progress_percentage:.1f}%."
        )

    return ToolResult(
        "goal_progress",
        answer,
        {
            "total_target": data.total_target,
            "total_saved": data.total_saved,
            "overall_progress_percentage": data.overall_progress_percentage,
            "goals": [
                {
                    "goal_name": goal.goal_name,
                    "target_amount": goal.target_amount,
                    "current_amount": goal.current_amount,
                    "progress_percentage": goal.progress_percentage,
                    "status": goal.status,
                }
                for goal in data.items
            ],
        },
    )


def _recommendations(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    month, year = period.month, period.year
    if month is None or year is None:
        month, year = resolve_period(None, None)
    label = f"{month_name[month]} {year}"

    income, income_count = _totals(db, user_id, period, TransactionType.INCOME)
    expenses, expense_count = _totals(db, user_id, period, TransactionType.EXPENSE)
    net = income - expenses
    rate = _percentage(net, income) if income > 0 else 0.0
    categories = _category_rows(db, user_id, period, TransactionType.EXPENSE)
    budgets = list_budgets(db, user_id, year, month)
    goals = list_goals(db, user_id)

    suggestions: list[str] = []

    if income_count == 0 and expense_count == 0:
        suggestions.append(
            "Add your income and a few expenses so advice can be based on your real "
            "records."
        )
        suggestions.append(
            "Create category budgets on the Budgets page to receive early "
            "overspending warnings."
        )
    else:
        exceeded = [item for item in budgets.items if item.status == "exceeded"]
        warnings = [item for item in budgets.items if item.status == "warning"]
        for item in exceeded[:2]:
            over = item.spent - item.monthly_limit
            suggestions.append(
                f"Trim {item.category} spending: you are {_money(over)} over its "
                f"{_money(item.monthly_limit)} limit for {label}."
            )
        for item in warnings[:1]:
            remaining = max(item.monthly_limit - item.spent, Decimal("0"))
            suggestions.append(
                f"Keep remaining {item.category} spending under {_money(remaining)} "
                f"to finish within its {_money(item.monthly_limit)} budget."
            )

        if income > 0:
            if rate < 20:
                target = (income * Decimal("0.20")).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                gap = max(target - net, Decimal("0"))
                suggestions.append(
                    f"Your savings rate is {rate:.1f}%; aim for 20% of income "
                    f"({_money(target)}) by setting aside {_money(gap)} more in "
                    f"{label.lower()}."
                )
            else:
                suggestions.append(
                    f"Your savings rate is {rate:.1f}%, above the 20% guideline. "
                    f"Consider moving part of your {_money(net)} net savings into a "
                    "dedicated savings goal."
                )
        elif expense_count > 0:
            suggestions.append(
                "Record your income as well, so savings-rate advice reflects your "
                "full picture."
            )

        if categories and expenses > 0:
            top_category, top_amount, _ = categories[0]
            share = _percentage(top_amount, expenses)
            if share >= 40:
                suggestions.append(
                    f"{top_category} is {share:.1f}% of your expenses "
                    f"({_money(top_amount)}); review it for one avoidable cost to cut."
                )

        if goals.items:
            overdue = next(
                (goal for goal in goals.items if goal.status == "overdue"), None
            )
            active = next((goal for goal in goals.items if goal.status == "active"), None)
            if overdue is not None:
                suggestions.append(
                    f"Your {overdue.goal_name} goal is overdue by "
                    f"{abs(overdue.days_remaining)} days; save "
                    f"{_money(overdue.suggested_monthly_savings)} per month or extend "
                    "the target date."
                )
            elif active is not None:
                suggestions.append(
                    f"Contribute {_money(active.suggested_monthly_savings)} per month "
                    f"to {active.goal_name} to stay on pace for "
                    f"{active.target_date.isoformat()}."
                )
        elif expenses > 0:
            suggestions.append(
                f"Start an emergency fund of at least 3 months of expenses "
                f"({_money(expenses * 3)}) as your first savings goal."
            )
        else:
            suggestions.append(
                "Create a savings goal on the Savings goals page to start tracking "
                "progress."
            )

        if not budgets.items:
            suggestions.append(
                "Create category budgets on the Budgets page so you get warnings "
                "before overspending."
            )

    seen: set[str] = set()
    suggestions = [s for s in suggestions if not (s in seen or seen.add(s))][:4]
    if not suggestions:
        suggestions = [
            "Your budgets, savings rate and goals look healthy this period. Keep "
            "recording transactions and review your limits monthly."
        ]

    intro = f"Educational suggestions based on your records ({period.label}):"
    body = "\n".join(f"{index}. {tip}" for index, tip in enumerate(suggestions, 1))
    answer = (
        f"{intro}\n{body}\n"
        "These are general educational tips, not professional financial advice."
    )
    return ToolResult(
        "recommendations",
        answer,
        {
            "period": period.label,
            "total_income": float(income),
            "total_expenses": float(expenses),
            "net_savings": float(net),
            "savings_rate": rate,
            "suggestions": suggestions,
            "budget_statuses": [
                {"category": item.category, "status": item.status}
                for item in budgets.items
            ],
            "goal_statuses": [
                {"goal_name": goal.goal_name, "status": goal.status}
                for goal in goals.items
            ],
        },
    )


def _recent_transactions(db: Session, user_id: int, intent: Intent) -> ToolResult:
    items, total = list_transactions(db, user_id, limit=5)
    if not items:
        return ToolResult(
            "recent_transactions",
            "You have not recorded any transactions yet.",
            {"transactions": [], "total": 0},
        )

    parts = []
    for item in items:
        direction = (
            "income" if item.transaction_type == TransactionType.INCOME else "expense"
        )
        label = item.description or item.category
        parts.append(
            f"{item.transaction_date.strftime('%d %b %Y')} — {label} "
            f"({item.category}) {_money(item.amount)} {direction}"
        )
    answer = (
        "Your latest transactions: " + "; ".join(parts)
        + f". You have {total} {'transaction' if total == 1 else 'transactions'} in total."
    )
    return ToolResult(
        "recent_transactions",
        answer,
        {
            "total": total,
            "transactions": [
                {
                    "date": item.transaction_date.isoformat(),
                    "description": item.description,
                    "category": item.category,
                    "amount": float(item.amount),
                    "transaction_type": item.transaction_type.value,
                }
                for item in items
            ],
        },
    )


def _spending_forecast(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    month, year = period.month, period.year
    if month is None or year is None:
        month, year = resolve_period(None, None)
    label = f"{month_name[month]} {year}"
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    total_days = (end - start).days
    month_period = Period(start=start, end=end, label=label, month=month, year=year)

    spent, count = _totals(db, user_id, month_period, TransactionType.EXPENSE)
    income, _ = _totals(db, user_id, month_period, TransactionType.INCOME)
    today = date.today()

    if today < start:
        return ToolResult(
            "spending_forecast",
            f"{label} has not started yet, so there is nothing to forecast.",
            {"period": label, "days_elapsed": 0, "total_days": total_days},
        )

    elapsed = total_days if today >= end else (today - start).days + 1
    average = (spent / Decimal(elapsed)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    projected = (
        spent
        if today >= end
        else (average * Decimal(total_days)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )
    projected_net = income - projected

    if today >= end:
        answer = (
            f"{label} is complete: you spent {_money(spent)} against "
            f"{_money(income)} income, leaving net savings of "
            f"{_money(income - spent)}."
        )
    elif count == 0:
        answer = (
            f"{label}, you have no recorded expenses so far, so the forecast is "
            f"{_money(0)} of spending by month end."
        )
    else:
        answer = (
            f"Based on {_money(spent)} spent over {elapsed} of {total_days} days in "
            f"{label}, you are on pace to spend about {_money(projected)} this month "
            f"(about {_money(average)} per day). With {_money(income)} income "
            f"recorded, projected net savings is {_money(projected_net)}."
        )

    return ToolResult(
        "spending_forecast",
        answer,
        {
            "period": label,
            "days_elapsed": elapsed,
            "total_days": total_days,
            "remaining_days": max(total_days - elapsed, 0),
            "spent_so_far": float(spent),
            "average_daily_spend": float(average),
            "projected_expenses": float(projected),
            "income_so_far": float(income),
            "projected_net_savings": float(projected_net),
        },
    )


def _percent_text(value: Decimal) -> str:
    return f"{float(value):g}%"


def _change_amount(simulation, base: Decimal) -> Decimal:
    if simulation.percentage is not None:
        return (base * simulation.percentage / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    return simulation.amount or Decimal("0")


def _signed_money(value: object) -> str:
    amount = _to_decimal(value)
    sign = "-" if amount < 0 else "+"
    return f"{sign}{_money(abs(amount))}"


def _what_if(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    simulation = intent.simulation
    income, _ = _totals(db, user_id, period, TransactionType.INCOME)
    expenses, _ = _totals(db, user_id, period, TransactionType.EXPENSE)
    net = income - expenses

    baseline = {
        "period": period.label,
        "total_income": float(income),
        "total_expenses": float(expenses),
        "net_savings": float(net),
    }

    if simulation is None:
        answer = (
            "Tell me the change to simulate, for example: \"What if I cut Food "
            "spending by 20% this month?\", \"What if I save ₹5,000 more?\" or "
            "\"What if my income increases by 10%?\"."
        )
        return ToolResult("what_if", answer, {**baseline, "supported": True})

    target = simulation.target
    percent = (
        f" ({_percent_text(simulation.percentage)})"
        if simulation.percentage is not None
        else ""
    )

    if target == "savings":
        change = _change_amount(simulation, income)
        new_income = income
        new_expenses = expenses
        new_net = net + change * Decimal(simulation.direction)
    elif target == "income":
        change = _change_amount(simulation, income)
        new_income = max(income + change * Decimal(simulation.direction), Decimal("0"))
        new_expenses = expenses
        new_net = new_income - new_expenses
    elif target == "category":
        rows = _category_rows(db, user_id, period, TransactionType.EXPENSE)
        match = next(
            (
                row
                for row in rows
                if row[0].lower() == (simulation.category or "").lower()
            ),
            None,
        )
        base_category = match[1] if match else Decimal("0")
        change = _change_amount(simulation, base_category)
        new_category = base_category + change * Decimal(simulation.direction)
        if new_category < 0:
            new_category = Decimal("0")
        new_income = income
        new_expenses = expenses - base_category + new_category
        new_net = new_income - new_expenses
    else:
        change = _change_amount(simulation, expenses)
        new_income = income
        new_expenses = expenses + change * Decimal(simulation.direction)
        if new_expenses < 0:
            new_expenses = Decimal("0")
        new_net = new_income - new_expenses

    delta = new_net - net

    if target == "savings":
        answer = (
            f"If you set aside an extra {_money(change)} in {period.label.lower()}, "
            f"your net savings would rise from {_money(net)} to {_money(new_net)} "
            f"(net change {_signed_money(delta)})."
        )
    elif target == "income":
        verb = "increase" if simulation.direction > 0 else "decrease"
        answer = (
            f"If your income were to {verb} by {_money(change)}{percent} in "
            f"{period.label.lower()}, it would go from {_money(income)} to "
            f"{_money(new_income)} and net savings from {_money(net)} to "
            f"{_money(new_net)} (net change {_signed_money(delta)})."
        )
    elif target == "category":
        verb = "cut" if simulation.direction < 0 else "increase"
        answer = (
            f"If you {verb} your {simulation.category} spending by {_money(change)}"
            f"{percent}, {period.label.lower()} expenses would go from "
            f"{_money(expenses)} to {_money(new_expenses)} and net savings from "
            f"{_money(net)} to {_money(new_net)} (net change {_signed_money(delta)})."
        )
    else:
        verb = "cut" if simulation.direction < 0 else "increase"
        answer = (
            f"If you {verb} your total spending by {_money(change)}{percent} in "
            f"{period.label.lower()}, expenses would go from {_money(expenses)} to "
            f"{_money(new_expenses)} and net savings from {_money(net)} to "
            f"{_money(new_net)} (net change {_signed_money(delta)})."
        )

    return ToolResult(
        "what_if",
        answer,
        {
            **baseline,
            "target": target,
            "category": simulation.category,
            "change_amount": float(change),
            "percentage": (
                float(simulation.percentage)
                if simulation.percentage is not None
                else None
            ),
            "direction": simulation.direction,
            "projected_income": float(new_income),
            "projected_expenses": float(new_expenses),
            "projected_net_savings": float(new_net),
            "net_change": float(delta),
        },
    )


def _emi(db: Session, user_id: int, intent: Intent) -> ToolResult:
    loan = intent.loan
    if loan is None:
        answer = (
            "Tell me the loan amount, interest rate and tenure to estimate the EMI, "
            "for example: \"EMI for a 5 lakh loan at 9% for 5 years\"."
        )
        return ToolResult("emi", answer, {"supported": True})

    result = calculate_loan(
        LoanCalculationRequest(
            principal=loan.principal,
            annual_interest_rate=loan.annual_interest_rate,
            tenure_months=loan.tenure_months,
        )
    )
    answer = (
        f"For a {_money(loan.principal)} loan at {float(loan.annual_interest_rate):g}% "
        f"for {loan.tenure_months} months, the EMI is about {_money(result.emi)} per "
        f"month. Total payment is about {_money(result.total_payment)}, of which "
        f"{_money(result.total_interest)} is interest."
    )
    return ToolResult(
        "emi",
        answer,
        {
            "principal": result.principal,
            "annual_interest_rate": result.annual_interest_rate,
            "tenure_months": result.tenure_months,
            "emi": result.emi,
            "total_interest": result.total_interest,
            "total_payment": result.total_payment,
        },
    )


def _affordability(db: Session, user_id: int, intent: Intent) -> ToolResult:
    period = intent.period
    amount = intent.amount
    income, _ = _totals(db, user_id, period, TransactionType.INCOME)
    expenses, _ = _totals(db, user_id, period, TransactionType.EXPENSE)
    net = income - expenses

    if amount is None:
        answer = (
            "Tell me the amount, for example: \"Can I afford a ₹15,000 purchase "
            "this month?\" and I'll compare it with your recorded surplus."
        )
        return ToolResult(
            "affordability",
            answer,
            {"period": period.label, "net_savings": float(net)},
        )

    remaining = net - amount
    affordable = remaining >= 0 and net > 0
    if affordable:
        answer = (
            f"{period.label}, your recorded income is {_money(income)} and expenses "
            f"{_money(expenses)}, leaving {_money(net)}. A purchase of {_money(amount)} "
            f"would still leave {_money(remaining)} this month."
        )
    else:
        shortfall = abs(remaining)
        answer = (
            f"{period.label}, your recorded surplus is {_money(net)}, so a "
            f"{_money(amount)} purchase is not covered by this month's cash flow "
            f"(short by about {_money(shortfall)}). This is a cash-flow check, not "
            "financial advice."
        )

    return ToolResult(
        "affordability",
        answer,
        {
            "period": period.label,
            "total_income": float(income),
            "total_expenses": float(expenses),
            "net_savings": float(net),
            "requested_amount": float(amount),
            "remaining_after": float(remaining),
            "affordable": affordable,
        },
    )


def _help(db: Session, user_id: int, intent: Intent) -> ToolResult:
    answer = (
        "I'm FinSage AI. I answer only from your verified FinSage records, so the "
        "numbers are never invented. Try asking:\n"
        "• How much did I spend this month?\n"
        "• Show my spending by category\n"
        "• What's my balance?\n"
        "• How are my budgets?\n"
        "• How are my savings goals?\n"
        "• How much will I spend by the end of the month?\n"
        "• What if I cut Food spending by 20%?\n"
        "• EMI for a 5 lakh loan at 9% for 5 years?\n"
        "• Can I afford a ₹15,000 purchase this month?\n"
        "• What should I do to improve my finances?"
    )
    return ToolResult(
        "help",
        answer,
        {
            "supported": [
                "spending",
                "income",
                "balance",
                "budgets",
                "goals",
                "recent transactions",
                "forecast",
                "what-if",
                "recommendations",
                "EMI",
                "affordability",
            ]
        },
    )


def _out_of_scope(db: Session, user_id: int, intent: Intent) -> ToolResult:
    return ToolResult(
        "out_of_scope",
        "I can only help with your personal finances and FinSage records, and I "
        "can't give investment, tax, legal or medical advice. Ask me about your "
        "spending, income, balance, budgets or savings goals, or ask for suggestions "
        "to improve your budget.",
        {},
    )


def _unknown(db: Session, user_id: int, intent: Intent) -> ToolResult:
    return ToolResult(
        "unknown",
        "I can answer questions about your spending, income, balance, budgets, "
        "savings goals and recent transactions, forecast month-end spending, "
        "simulate a what-if change, and suggest improvements based on your records. "
        "Try: \"How much did I spend this month?\", \"How much will I spend by month "
        "end?\" or \"What if I cut Food spending by 20%?\".",
        {},
    )


_HANDLERS = {
    "spending_total": _spending_total,
    "category_spending": _category_spending,
    "income_total": _income_total,
    "balance": _balance,
    "overview": _overview,
    "budget_status": _budget_status,
    "goal_progress": _goal_progress,
    "recent_transactions": _recent_transactions,
    "spending_forecast": _spending_forecast,
    "what_if": _what_if,
    "recommendations": _recommendations,
    "emi": _emi,
    "affordability": _affordability,
    "help": _help,
    "out_of_scope": _out_of_scope,
    "unknown": _unknown,
}


def run_tool(db: Session, user_id: int, intent: Intent) -> ToolResult:
    handler = _HANDLERS.get(intent.name, _unknown)
    result = handler(db, user_id, intent)
    result.facts.setdefault("intent", result.intent)
    return result
