"""AI insights computed from the user's own records.

Forecasting, anomaly detection, a financial-health score and recurring-payment
detection are all derived deterministically (SQL aggregates + the statistics
helpers in ``app.ml.insights``). No data leaves the application.
"""

import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import mean, median

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml.insights import (
    blended_forecast,
    coefficient_of_variation,
    z_score,
)
from app.models import Transaction, TransactionType
from app.schemas.insights import (
    AnomalyItem,
    AnomalyResponse,
    ExpenseForecastResponse,
    FinancialHealthResponse,
    ForecastCategory,
    HealthComponent,
    MonthlyReportResponse,
    SubscriptionItem,
    SubscriptionResponse,
)
from app.services.analytics_service import (
    get_category_breakdown,
    get_monthly_series,
    get_summary,
    shift_month,
)
from app.services.budget_service import list_budgets
from app.services.savings_goal_service import list_goals

_GRADES = (
    (80, "Excellent"),
    (60, "Good"),
    (40, "Fair"),
    (0, "Needs attention"),
)


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _money(value: float) -> float:
    return round(value, 2)


def get_expense_forecast(
    db: Session, user_id: int, end_year: int, end_month: int, months: int = 6
) -> ExpenseForecastResponse:
    """Project next month's spending from the recent monthly history."""
    series = get_monthly_series(
        db, user_id, months, end_month=end_month, end_year=end_year
    )
    expense_values = [point.total_expenses for point in series.points]
    income_values = [point.total_income for point in series.points]

    projected_expenses = _money(blended_forecast(expense_values))
    projected_income = _money(blended_forecast(income_values))

    category_series: dict[str, list[float]] = defaultdict(
        lambda: [0.0] * months
    )
    for index, offset in enumerate(range(months - 1, -1, -1)):
        year, month = shift_month(end_year, end_month, -offset)
        breakdown = get_category_breakdown(
            db, user_id, year, month, TransactionType.EXPENSE
        )
        for item in breakdown.items:
            category_series[item.category][index] = item.amount

    categories = [
        ForecastCategory(
            category=category,
            projected_amount=_money(blended_forecast(values)),
            history=[_money(value) for value in values],
        )
        for category, values in category_series.items()
        if any(values)
    ]
    categories.sort(key=lambda item: item.projected_amount, reverse=True)

    return ExpenseForecastResponse(
        month=end_month,
        year=end_year,
        projected_expenses=projected_expenses,
        projected_income=projected_income,
        projected_net_savings=_money(projected_income - projected_expenses),
        method="linear_trend_plus_moving_average",
        history=series.points,
        categories=categories[:10],
    )


def get_anomalies(
    db: Session, user_id: int, year: int, month: int, threshold: float = 2.0
) -> AnomalyResponse:
    """Flag this month's expenses that are statistical outliers for their category."""
    start, end = _month_bounds(year, month)
    baseline_start = start
    for _ in range(6):
        baseline_start_year, baseline_start_month = shift_month(
            baseline_start.year, baseline_start.month, -1
        )
        baseline_start = date(baseline_start_year, baseline_start_month, 1)

    rows = list(
        db.scalars(
            select(Transaction)
            .where(
                Transaction.user_id == user_id,
                Transaction.transaction_type == TransactionType.EXPENSE,
                Transaction.transaction_date >= baseline_start,
                Transaction.transaction_date < end,
            )
            .order_by(Transaction.transaction_date.asc())
        ).all()
    )

    current = [row for row in rows if row.transaction_date >= start]
    baseline_by_category: dict[str, list[float]] = defaultdict(list)
    overall_baseline: list[float] = []
    for row in rows:
        if row.transaction_date < start:
            amount = float(row.amount)
            baseline_by_category[row.category].append(amount)
            overall_baseline.append(amount)

    items: list[AnomalyItem] = []
    for row in current:
        values = baseline_by_category.get(row.category) or overall_baseline
        if len(values) < 2:
            continue
        amount = float(row.amount)
        average = mean(values)
        score = z_score(amount, values)
        if amount > average and score >= threshold:
            items.append(
                AnomalyItem(
                    transaction_id=row.id,
                    transaction_date=row.transaction_date,
                    description=row.description,
                    category=row.category,
                    amount=_money(amount),
                    baseline_average=_money(average),
                    z_score=round(score, 2),
                    reason=(
                        f"{row.category} spending is well above its recent "
                        f"average of ₹{average:,.2f}"
                    ),
                )
            )

    items.sort(key=lambda item: item.z_score, reverse=True)
    items = items[:10]
    message = (
        f"Found {len(items)} unusual expense"
        f"{'' if len(items) == 1 else 's'} this month."
        if items
        else "No unusual transactions detected this month."
    )
    return AnomalyResponse(
        month=month,
        year=year,
        threshold=threshold,
        items=items,
        message=message,
    )


def _grade(score: float) -> str:
    for minimum, label in _GRADES:
        if score >= minimum:
            return label
    return _GRADES[-1][1]


def get_financial_health(
    db: Session, user_id: int, year: int, month: int
) -> FinancialHealthResponse:
    """Blend savings, budgets, goals, stability and buffer into a 0-100 score."""
    series = get_monthly_series(
        db, user_id, 6, end_month=month, end_year=year
    )
    latest = series.points[-1]
    budgets = list_budgets(db, user_id, year, month)
    goals = list_goals(db, user_id)

    savings_rate = (
        latest.net_savings / latest.total_income * 100
        if latest.total_income > 0
        else 0.0
    )
    savings_score = round(max(0.0, min(savings_rate / 20.0, 1.0)) * 30, 1)

    if budgets.items:
        total = len(budgets.items)
        weight = sum(
            1.0 if item.status == "ok" else 0.5 if item.status == "warning" else 0.0
            for item in budgets.items
        )
        budget_score = round(25 * weight / total, 1)
        budget_detail = (
            f"{sum(1 for item in budgets.items if item.status == 'ok')} of {total} "
            "budgets on track"
        )
    else:
        budget_score = 15.0
        budget_detail = "No budgets configured yet"

    if goals.items:
        goal_score = round(
            20 * min(goals.overall_progress_percentage, 100.0) / 100.0, 1
        )
        goal_detail = f"{goals.overall_progress_percentage:.1f}% average goal progress"
    else:
        goal_score = 10.0
        goal_detail = "No savings goals configured yet"

    expense_values = [
        point.total_expenses for point in series.points if point.total_expenses > 0
    ]
    volatility = coefficient_of_variation(expense_values)
    stability_score = round(15 * max(0.0, min(1.0, 1.0 - volatility)), 1)
    stability_detail = (
        "Spending is fairly stable month to month"
        if volatility <= 0.35
        else "Spending varies significantly month to month"
    )

    if latest.total_expenses > 0:
        buffer_months = max(latest.net_savings, 0.0) / latest.total_expenses
    else:
        buffer_months = 0.0
    emergency_score = round(10 * max(0.0, min(buffer_months / 3.0, 1.0)), 1)
    emergency_detail = (
        f"Current surplus covers about {buffer_months:.1f} month(s) of expenses"
    )

    components = [
        HealthComponent(
            label="Savings rate",
            score=savings_score,
            max_score=30,
            detail=f"Keeping {savings_rate:.1f}% of income this month",
        ),
        HealthComponent(
            label="Budget adherence",
            score=budget_score,
            max_score=25,
            detail=budget_detail,
        ),
        HealthComponent(
            label="Goal progress",
            score=goal_score,
            max_score=20,
            detail=goal_detail,
        ),
        HealthComponent(
            label="Spending stability",
            score=stability_score,
            max_score=15,
            detail=stability_detail,
        ),
        HealthComponent(
            label="Emergency buffer",
            score=emergency_score,
            max_score=10,
            detail=emergency_detail,
        ),
    ]
    total_score = round(sum(component.score for component in components), 1)
    grade = _grade(total_score)
    summary = (
        f"Your financial health score is {total_score:.1f}/100 ({grade}). "
        f"Savings rate {savings_rate:.1f}%, "
        f"{len(budgets.items)} budget(s) and {len(goals.items)} goal(s) tracked."
    )

    return FinancialHealthResponse(
        month=month,
        year=year,
        score=total_score,
        grade=grade,
        summary=summary,
        components=components,
    )


def _normalise_description(description: str) -> str:
    text = re.sub(r"\d+", "", description.lower())
    text = re.sub(r"[^a-z ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _recurrence(interval_days: float) -> tuple[str, float] | None:
    if 25 <= interval_days <= 35:
        return "Monthly", 1.0
    if 6 <= interval_days <= 8:
        return "Weekly", 4.345
    if 12 <= interval_days <= 16:
        return "Fortnightly", 2.172
    return None


def get_subscriptions(
    db: Session, user_id: int, lookback_days: int = 180, today: date | None = None
) -> SubscriptionResponse:
    """Detect recurring subscriptions from repeated, similar expenses."""
    reference = today or date.today()
    since = reference - timedelta(days=lookback_days)
    rows = list(
        db.scalars(
            select(Transaction)
            .where(
                Transaction.user_id == user_id,
                Transaction.transaction_type == TransactionType.EXPENSE,
                Transaction.transaction_date >= since,
                Transaction.description.is_not(None),
            )
            .order_by(Transaction.transaction_date.asc())
        ).all()
    )

    groups: dict[str, list[Transaction]] = defaultdict(list)
    for row in rows:
        key = _normalise_description(row.description or "")
        if key:
            groups[key].append(row)

    items: list[SubscriptionItem] = []
    for key, entries in groups.items():
        if len(entries) < 2:
            continue
        amounts = [float(entry.amount) for entry in entries]
        average = mean(amounts)
        if average <= 0 or (max(amounts) - min(amounts)) > 0.25 * average:
            continue

        dates = sorted(entry.transaction_date for entry in entries)
        gaps = [
            (dates[index] - dates[index - 1]).days
            for index in range(1, len(dates))
        ]
        if not gaps:
            continue
        interval = median(gaps)
        recurrence = _recurrence(interval)
        if recurrence is None:
            continue

        frequency, monthly_factor = recurrence
        category = Counter(entry.category for entry in entries).most_common(1)[0][0]
        last_date = dates[-1]
        items.append(
            SubscriptionItem(
                description=entries[-1].description or key.title(),
                category=category,
                average_amount=_money(average),
                occurrences=len(entries),
                interval_days=int(round(interval)),
                frequency=frequency,
                last_date=last_date,
                next_expected=last_date + timedelta(days=int(round(interval))),
                monthly_cost=_money(average * monthly_factor),
                confidence=round(min(len(entries) / 4.0, 1.0), 2),
            )
        )

    items.sort(key=lambda item: item.monthly_cost, reverse=True)
    monthly_total = _money(sum(item.monthly_cost for item in items))
    message = (
        f"Detected {len(items)} recurring payment"
        f"{'' if len(items) == 1 else 's'} costing about ₹{monthly_total:,.2f} per month."
        if items
        else "No recurring subscriptions detected yet."
    )
    return SubscriptionResponse(
        monthly_total=monthly_total, items=items, message=message
    )


def get_monthly_report(
    db: Session, user_id: int, year: int, month: int
) -> MonthlyReportResponse:
    """Deterministic narrative summary combining KPIs, forecast and health."""
    summary = get_summary(db, user_id, year, month)
    health = get_financial_health(db, user_id, year, month)
    forecast = get_expense_forecast(db, user_id, year, month)

    top_category = (
        summary.top_expense_category.category
        if summary.top_expense_category
        else None
    )
    summary_text = (
        f"In {month:02d}/{year}, income was ₹{summary.total_income:,.2f} and "
        f"expenses were ₹{summary.total_expenses:,.2f}, leaving net savings of "
        f"₹{summary.net_savings:,.2f} (savings rate {summary.savings_rate:.1f}%). "
        f"The financial health score is {health.score:.1f}/100 ({health.grade}). "
        f"Next month's expenses are projected at about "
        f"₹{forecast.projected_expenses:,.2f}."
    )
    if top_category:
        summary_text += f" The largest expense category was {top_category}."

    return MonthlyReportResponse(
        month=month,
        year=year,
        summary_text=summary_text,
        total_income=summary.total_income,
        total_expenses=summary.total_expenses,
        net_savings=summary.net_savings,
        savings_rate=summary.savings_rate,
        health_score=health.score,
        health_grade=health.grade,
        projected_expenses=forecast.projected_expenses,
        top_category=top_category,
    )
