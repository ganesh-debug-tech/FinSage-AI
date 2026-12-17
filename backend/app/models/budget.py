"""Monthly, category-wise budget model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("monthly_limit > 0", name="ck_budgets_limit_positive"),
        CheckConstraint("month BETWEEN 1 AND 12", name="ck_budgets_month_valid"),
        CheckConstraint("year BETWEEN 2000 AND 2100", name="ck_budgets_year_valid"),
        UniqueConstraint(
            "user_id", "category", "month", "year", name="uq_budgets_user_category_period"
        ),
        Index("ix_budgets_user_period", "user_id", "year", "month"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    monthly_limit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    month: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="budgets")

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return (
            f"<Budget id={self.id} user_id={self.user_id} category={self.category!r} "
            f"{self.month:02d}/{self.year} limit={self.monthly_limit}>"
        )
