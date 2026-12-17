"""Monthly category budget endpoints."""

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.dependencies import CurrentUser, DBSession
from app.schemas.budget import (
    BudgetCreate,
    BudgetListResponse,
    BudgetResponse,
    BudgetSuggestionsResponse,
    BudgetUpdate,
)
from app.services.analytics_service import resolve_period
from app.services.budget_service import (
    BudgetNotFoundError,
    DuplicateBudgetError,
    InvalidBudgetCategoryError,
    create_budget,
    delete_budget,
    get_budget,
    list_budgets,
    suggest_budgets,
    update_budget,
)

router = APIRouter(prefix="/budgets", tags=["Budgets"])


def _invalid_category(exc: InvalidBudgetCategoryError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=f"Invalid category. Allowed categories: {', '.join(exc.allowed)}",
    )


@router.get(
    "",
    response_model=BudgetListResponse,
    summary="List budgets for a month with live spending",
)
def read_budgets(
    current_user: CurrentUser,
    db: DBSession,
    month: int | None = Query(default=None, ge=1, le=12),
    year: int | None = Query(default=None, ge=2000, le=2100),
) -> BudgetListResponse:
    resolved_month, resolved_year = resolve_period(month, year)
    return list_budgets(db, current_user.id, resolved_year, resolved_month)


@router.post(
    "",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a category budget",
    responses={
        409: {"description": "Budget already exists for this category and month"},
        422: {"description": "Validation error or invalid category"},
    },
)
def create_new_budget(
    payload: BudgetCreate, current_user: CurrentUser, db: DBSession
) -> BudgetResponse:
    try:
        return create_budget(db, current_user.id, payload)
    except InvalidBudgetCategoryError as exc:
        raise _invalid_category(exc) from None
    except DuplicateBudgetError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A budget already exists for this category and month",
        ) from None


@router.get(
    "/suggestions",
    response_model=BudgetSuggestionsResponse,
    summary="Recommended budget limits from recent spending",
)
def read_budget_suggestions(
    current_user: CurrentUser,
    db: DBSession,
    months: int = Query(default=3, ge=1, le=12),
) -> BudgetSuggestionsResponse:
    return suggest_budgets(db, current_user.id, months)


@router.get(
    "/{budget_id}",
    response_model=BudgetResponse,
    summary="Get one of the current user's budgets",
    responses={404: {"description": "Budget not found"}},
)
def read_budget(
    budget_id: int, current_user: CurrentUser, db: DBSession
) -> BudgetResponse:
    try:
        return get_budget(db, current_user.id, budget_id)
    except BudgetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found"
        ) from None


@router.put(
    "/{budget_id}",
    response_model=BudgetResponse,
    summary="Update a budget",
    responses={
        404: {"description": "Budget not found"},
        409: {"description": "Budget already exists for this category and month"},
    },
)
def update_existing_budget(
    budget_id: int,
    payload: BudgetUpdate,
    current_user: CurrentUser,
    db: DBSession,
) -> BudgetResponse:
    try:
        return update_budget(db, current_user.id, budget_id, payload)
    except BudgetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found"
        ) from None
    except InvalidBudgetCategoryError as exc:
        raise _invalid_category(exc) from None
    except DuplicateBudgetError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A budget already exists for this category and month",
        ) from None


@router.delete(
    "/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a budget",
    responses={404: {"description": "Budget not found"}},
)
def delete_existing_budget(
    budget_id: int, current_user: CurrentUser, db: DBSession
) -> Response:
    try:
        delete_budget(db, current_user.id, budget_id)
    except BudgetNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found"
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
