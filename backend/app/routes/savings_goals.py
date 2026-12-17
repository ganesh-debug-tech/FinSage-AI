"""Savings goal endpoints."""

from fastapi import APIRouter, HTTPException, Response, status

from app.core.dependencies import CurrentUser, DBSession
from app.schemas.savings_goal import (
    SavingsGoalCreate,
    SavingsGoalListResponse,
    SavingsGoalResponse,
    SavingsGoalUpdate,
)
from app.services.savings_goal_service import (
    SavingsGoalNotFoundError,
    create_goal,
    delete_goal,
    get_goal,
    list_goals,
    update_goal,
)

router = APIRouter(prefix="/goals", tags=["Savings Goals"])


@router.get(
    "",
    response_model=SavingsGoalListResponse,
    summary="List savings goals with progress metrics",
)
def read_goals(
    current_user: CurrentUser, db: DBSession
) -> SavingsGoalListResponse:
    return list_goals(db, current_user.id)


@router.post(
    "",
    response_model=SavingsGoalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a savings goal",
)
def create_new_goal(
    payload: SavingsGoalCreate, current_user: CurrentUser, db: DBSession
) -> SavingsGoalResponse:
    return create_goal(db, current_user.id, payload)


@router.get(
    "/{goal_id}",
    response_model=SavingsGoalResponse,
    summary="Get one of the current user's savings goals",
    responses={404: {"description": "Savings goal not found"}},
)
def read_goal(
    goal_id: int, current_user: CurrentUser, db: DBSession
) -> SavingsGoalResponse:
    try:
        return get_goal(db, current_user.id, goal_id)
    except SavingsGoalNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Savings goal not found"
        ) from None


@router.put(
    "/{goal_id}",
    response_model=SavingsGoalResponse,
    summary="Update a savings goal (including amount saved)",
    responses={404: {"description": "Savings goal not found"}},
)
def update_existing_goal(
    goal_id: int,
    payload: SavingsGoalUpdate,
    current_user: CurrentUser,
    db: DBSession,
) -> SavingsGoalResponse:
    try:
        return update_goal(db, current_user.id, goal_id, payload)
    except SavingsGoalNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Savings goal not found"
        ) from None


@router.delete(
    "/{goal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a savings goal",
    responses={404: {"description": "Savings goal not found"}},
)
def delete_existing_goal(
    goal_id: int, current_user: CurrentUser, db: DBSession
) -> Response:
    try:
        delete_goal(db, current_user.id, goal_id)
    except SavingsGoalNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Savings goal not found"
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
