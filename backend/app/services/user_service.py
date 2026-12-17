"""User account operations: lookup, registration and authentication."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import DEFAULT_EXPENSE_CATEGORIES
from app.core.security import hash_password, verify_dummy_password, verify_password
from app.models import ExpenseCategory, User


class EmailAlreadyRegisteredError(Exception):
    """Raised when an email is already used by another account."""


def get_user_by_email(db: Session, email: str) -> User | None:
    """Find a user by email, case-insensitively."""
    normalised = email.strip().lower()
    return db.scalar(select(User).where(User.email == normalised))


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """Find a user by primary key."""
    return db.get(User, user_id)


def create_user(db: Session, *, name: str, email: str, password: str) -> User:
    """Create an account and seed its default expense categories.

    Raises ``EmailAlreadyRegisteredError`` if the email exists.
    """
    normalised = email.strip().lower()

    if get_user_by_email(db, normalised) is not None:
        raise EmailAlreadyRegisteredError

    user = User(
        name=name.strip(),
        email=normalised,
        password_hash=hash_password(password),
    )
    db.add(user)
    try:
        db.flush()
        db.add_all(
            ExpenseCategory(user_id=user.id, category_name=category)
            for category in DEFAULT_EXPENSE_CATEGORIES
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmailAlreadyRegisteredError from exc

    db.refresh(user)
    return user


def authenticate_user(db: Session, *, email: str, password: str) -> User | None:
    """Return the user when credentials are valid, otherwise ``None``."""
    user = get_user_by_email(db, email)
    if user is None:
        verify_dummy_password(password)
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
