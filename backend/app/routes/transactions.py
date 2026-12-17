"""Transaction management endpoints (income and expenses)."""

from datetime import date

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.dependencies import CurrentUser, DBSession
from app.ml.categorizer import suggest_category
from app.models.enums import TransactionType
from app.schemas.transaction import (
    CategoryListResponse,
    CategorySuggestionResponse,
    TransactionCreate,
    TransactionImportRequest,
    TransactionImportResponse,
    TransactionListResponse,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.csv_import_service import import_transactions
from app.services.transaction_service import (
    InvalidCategoryError,
    TransactionNotFoundError,
    create_transaction,
    delete_transaction,
    get_available_categories,
    get_transaction,
    list_transactions,
    update_transaction,
)

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get(
    "/categories",
    response_model=CategoryListResponse,
    summary="List categories available to the current user",
)
def read_categories(current_user: CurrentUser, db: DBSession) -> CategoryListResponse:
    return CategoryListResponse(**get_available_categories(db, current_user.id))


@router.get(
    "/suggest-category",
    response_model=CategorySuggestionResponse,
    summary="Suggest a category using keywords plus an ML model trained on history",
)
def suggest_transaction_category(
    current_user: CurrentUser,
    db: DBSession,
    description: str = Query(min_length=2, max_length=255),
    transaction_type: TransactionType = Query(default=TransactionType.EXPENSE),
) -> CategorySuggestionResponse:
    category, confidence, method = suggest_category(
        db, current_user.id, transaction_type, description
    )
    return CategorySuggestionResponse(
        category=category, confidence=confidence, method=method
    )


@router.post(
    "/import",
    response_model=TransactionImportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Import transactions from CSV text",
    responses={422: {"description": "Unparseable CSV or missing columns"}},
)
def import_transaction_rows(
    payload: TransactionImportRequest, current_user: CurrentUser, db: DBSession
) -> TransactionImportResponse:
    return import_transactions(db, current_user.id, payload)


@router.get(
    "",
    response_model=TransactionListResponse,
    summary="List the current user's transactions",
)
def read_transactions(
    current_user: CurrentUser,
    db: DBSession,
    start_date: date | None = Query(default=None, description="Inclusive lower date bound"),
    end_date: date | None = Query(default=None, description="Inclusive upper date bound"),
    category: str | None = Query(default=None, max_length=50),
    transaction_type: TransactionType | None = Query(default=None),
    search: str | None = Query(
        default=None, max_length=100, description="Search description or category"
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> TransactionListResponse:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date cannot be after end_date",
        )

    items, total = list_transactions(
        db,
        current_user.id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        transaction_type=transaction_type,
        search=search,
        limit=limit,
        offset=offset,
    )
    return TransactionListResponse(
        items=items, total=total, limit=limit, offset=offset
    )


@router.post(
    "",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create an income or expense transaction",
    responses={422: {"description": "Validation error or invalid category"}},
)
def create_new_transaction(
    payload: TransactionCreate, current_user: CurrentUser, db: DBSession
) -> TransactionResponse:
    try:
        transaction = create_transaction(db, current_user.id, payload)
    except InvalidCategoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid category. Allowed categories: {', '.join(exc.allowed)}",
        ) from None
    return TransactionResponse.model_validate(transaction)


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Get one of the current user's transactions",
    responses={404: {"description": "Transaction not found"}},
)
def read_transaction(
    transaction_id: int, current_user: CurrentUser, db: DBSession
) -> TransactionResponse:
    try:
        transaction = get_transaction(db, current_user.id, transaction_id)
    except TransactionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found"
        ) from None
    return TransactionResponse.model_validate(transaction)


@router.put(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Update a transaction (including category correction)",
    responses={404: {"description": "Transaction not found"}},
)
def update_existing_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    current_user: CurrentUser,
    db: DBSession,
) -> TransactionResponse:
    try:
        transaction = update_transaction(db, current_user.id, transaction_id, payload)
    except TransactionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found"
        ) from None
    except InvalidCategoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid category. Allowed categories: {', '.join(exc.allowed)}",
        ) from None
    return TransactionResponse.model_validate(transaction)


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a transaction",
    responses={404: {"description": "Transaction not found"}},
)
def delete_existing_transaction(
    transaction_id: int, current_user: CurrentUser, db: DBSession
) -> Response:
    try:
        delete_transaction(db, current_user.id, transaction_id)
    except TransactionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found"
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
