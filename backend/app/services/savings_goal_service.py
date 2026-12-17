"""User-scoped savings goals with deterministic progress metrics."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from math import ceil

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SavingsGoal
from app.schemas.savings_goal import (
    SavingsGoalCreate,
    SavingsGoalListResponse,
    SavingsGoalResponse,
    SavingsGoalUpdate,
)


class SavingsGoalNotFoundError(Exception):
    """Raised when a savings goal does not exist for the current user."""


def _to_decimal(value: object) -> Decimal:
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _money(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _percentage(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _metrics(
    target: Decimal, current: Decimal, target_date: date, today: date
) -> dict:
    remaining = max(target - current, Decimal("0"))
    progress = _percentage(current / target * Decimal("100")) if target > 0 else 0.0
    days_remaining = (target_date - today).days

    if remaining == 0:
        status = "completed"
        months_remaining = 0
        suggested = Decimal("0")
    elif days_remaining < 0:
        status = "overdue"
        months_remaining = 0
        suggested = remaining
    else:
        status = "active"
        months_remaining = max(1, ceil(days_remaining / 30))
        suggested = remaining / months_remaining

    return {
        "remaining_amount": _money(remaining),
        "progress_percentage": progress,
        "days_remaining": days_remaining,
        "months_remaining": months_remaining,
        "suggested_monthly_savings": _money(suggested),
        "status": status,
    }


def _build_response(goal: SavingsGoal, today: date | None = None) -> SavingsGoalResponse:
    reference = today or date.today()
    target = _to_decimal(goal.target_amount)
    current = _to_decimal(goal.current_amount)
    metrics = _metrics(target, current, goal.target_date, reference)
    return SavingsGoalResponse(
        id=goal.id,
        goal_name=goal.goal_name,
        target_amount=_money(target),
        current_amount=_money(current),
        target_date=goal.target_date,
        created_at=goal.created_at,
        **metrics,
    )


def list_goals(db: Session, user_id: int) -> SavingsGoalListResponse:
    goals = list(
        db.scalars(
            select(SavingsGoal)
            .where(SavingsGoal.user_id == user_id)
            .order_by(SavingsGoal.target_date.asc(), SavingsGoal.id.asc())
        ).all()
    )
    today = date.today()
    items = [_build_response(goal, today) for goal in goals]
    total_target = sum((item.target_amount for item in items), 0.0)
    total_saved = sum((item.current_amount for item in items), 0.0)
    overall = round(total_saved / total_target * 100, 1) if total_target > 0 else 0.0

    return SavingsGoalListResponse(
        items=items,
        total_target=round(total_target, 2),
        total_saved=round(total_saved, 2),
        overall_progress_percentage=overall,
    )


def get_goal(db: Session, user_id: int, goal_id: int) -> SavingsGoalResponse:
    goal = db.scalar(
        select(SavingsGoal).where(
            SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id
        )
    )
    if goal is None:
        raise SavingsGoalNotFoundError
    return _build_response(goal)


def create_goal(
    db: Session, user_id: int, payload: SavingsGoalCreate
) -> SavingsGoalResponse:
    goal = SavingsGoal(
        user_id=user_id,
        goal_name=payload.goal_name,
        target_amount=payload.target_amount,
        current_amount=payload.current_amount,
        target_date=payload.target_date,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _build_response(goal)


def update_goal(
    db: Session, user_id: int, goal_id: int, payload: SavingsGoalUpdate
) -> SavingsGoalResponse:
    goal = db.scalar(
        select(SavingsGoal).where(
            SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id
        )
    )
    if goal is None:
        raise SavingsGoalNotFoundError

    data = payload.model_dump(exclude_unset=True, exclude_none=True)
    for field in ("goal_name", "target_amount", "current_amount", "target_date"):
        if field in data:
            setattr(goal, field, data[field])

    if data:
        db.commit()
        db.refresh(goal)
    return _build_response(goal)


def delete_goal(db: Session, user_id: int, goal_id: int) -> None:
    goal = db.scalar(
        select(SavingsGoal).where(
            SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id
        )
    )
    if goal is None:
        raise SavingsGoalNotFoundError
    db.delete(goal)
    db.commit()
