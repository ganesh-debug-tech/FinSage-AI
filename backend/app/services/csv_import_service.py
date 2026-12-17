"""CSV transaction import with column mapping and auto-categorisation."""

import csv
import io
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Transaction, TransactionType
from app.schemas.transaction import (
    TransactionImportRequest,
    TransactionImportResponse,
)
from app.services.categorization import categorize_description
from app.services.transaction_service import get_available_categories

_MAX_ROWS = 2000
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d")

_TYPE_ALIASES = {
    "expense": TransactionType.EXPENSE,
    "debit": TransactionType.EXPENSE,
    "withdrawal": TransactionType.EXPENSE,
    "dr": TransactionType.EXPENSE,
    "income": TransactionType.INCOME,
    "credit": TransactionType.INCOME,
    "deposit": TransactionType.INCOME,
    "cr": TransactionType.INCOME,
}


def _parse_date(value: str, preferred_format: str) -> date:
    formats = [preferred_format, *_DATE_FORMATS]
    for fmt in dict.fromkeys(formats):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unrecognised date '{value}'")


def _parse_amount(value: str) -> Decimal:
    cleaned = (
        value.replace("₹", "")
        .replace("$", "")
        .replace(",", "")
        .replace(" ", "")
        .strip()
    )
    try:
        return Decimal(cleaned)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"invalid amount '{value}'") from exc


def _parse_type(value: str | None, default: TransactionType) -> TransactionType:
    if value is None or not value.strip():
        return default
    return _TYPE_ALIASES.get(value.strip().lower(), default)


def _resolve_category(
    db: Session,
    user_id: int,
    transaction_type: TransactionType,
    category_value: str | None,
    description: str | None,
) -> str:
    if category_value:
        available = get_available_categories(db, user_id)
        key = (
            "expense_categories"
            if transaction_type == TransactionType.EXPENSE
            else "income_categories"
        )
        lookup = {name.lower(): name for name in available[key]}
        match = lookup.get(category_value.strip().lower())
        if match is not None:
            return match
    return categorize_description(transaction_type, description)


def import_transactions(
    db: Session, user_id: int, payload: TransactionImportRequest
) -> TransactionImportResponse:
    reader = csv.DictReader(io.StringIO(payload.csv_text))
    if reader.fieldnames is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="CSV has no header row",
        )

    fieldnames = set(reader.fieldnames)
    required = {payload.date_column, payload.amount_column}
    missing = required - fieldnames
    if missing:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"CSV is missing column(s): {', '.join(sorted(missing))}",
        )

    type_column = payload.type_column
    if type_column is None:
        type_column = next(
            (
                name
                for name in ("type", "transaction_type", "kind", "direction")
                if name in fieldnames
            ),
            None,
        )
    category_column = payload.category_column
    if category_column is None:
        category_column = next(
            (name for name in ("category", "category_name") if name in fieldnames),
            None,
        )

    errors: list[str] = []
    staged: list[Transaction] = []
    skipped = 0

    for row_number, row in enumerate(reader, start=2):
        if len(staged) >= _MAX_ROWS:
            errors.append(f"Row {row_number}: import limit of {_MAX_ROWS} rows reached")
            break

        try:
            raw_amount = _parse_amount(row.get(payload.amount_column, ""))
            if raw_amount <= 0:
                raise ValueError("amount must be positive")
            transaction_date = _parse_date(
                row.get(payload.date_column, ""), payload.date_format
            )
            description = (row.get(payload.description_column) or "").strip() or None
            if description and len(description) > 255:
                description = description[:255]
            transaction_type = _parse_type(
                row.get(type_column) if type_column else None,
                payload.default_type,
            )
            category = _resolve_category(
                db,
                user_id,
                transaction_type,
                row.get(category_column) if category_column else None,
                description,
            )
        except ValueError as exc:
            skipped += 1
            if len(errors) < 20:
                errors.append(f"Row {row_number}: {exc}")
            continue

        staged.append(
            Transaction(
                user_id=user_id,
                amount=raw_amount,
                transaction_type=transaction_type,
                category=category,
                description=description,
                transaction_date=transaction_date,
            )
        )

    if staged:
        db.add_all(staged)
        db.commit()
        for transaction in staged:
            db.refresh(transaction)

    return TransactionImportResponse(
        imported=len(staged),
        skipped=skipped,
        imported_ids=[transaction.id for transaction in staged],
        errors=errors,
    )
