"""Transaction request/response schemas."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import TransactionType


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class TransactionBase(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    transaction_type: TransactionType
    category: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date

    @field_validator("category", "description")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class TransactionCreate(TransactionBase):
    """Payload for creating a transaction. Category may be omitted for auto-detection."""


class TransactionUpdate(BaseModel):
    """Partial update. Only provided fields are applied."""

    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    transaction_type: TransactionType | None = None
    category: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=255)
    transaction_date: date | None = None

    @field_validator("category", "description")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        return _clean_optional_text(value)


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: float
    transaction_type: TransactionType
    category: str
    description: str | None
    transaction_date: date
    created_at: datetime


class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    total: int
    limit: int
    offset: int


class CategoryListResponse(BaseModel):
    expense_categories: list[str]
    income_categories: list[str]


class CategorySuggestionResponse(BaseModel):
    category: str
    confidence: float
    method: str


class TransactionImportRequest(BaseModel):
    """Import transactions from CSV text with explicit column mapping."""

    csv_text: str = Field(min_length=1, max_length=2_000_000)
    date_column: str = Field(default="date", max_length=50)
    amount_column: str = Field(default="amount", max_length=50)
    description_column: str = Field(default="description", max_length=50)
    type_column: str | None = Field(default=None, max_length=50)
    category_column: str | None = Field(default=None, max_length=50)
    default_type: TransactionType = TransactionType.EXPENSE
    date_format: str = Field(default="%Y-%m-%d", max_length=30)


class TransactionImportResponse(BaseModel):
    imported: int
    skipped: int
    imported_ids: list[int]
    errors: list[str]
