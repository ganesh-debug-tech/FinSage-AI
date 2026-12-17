"""Password hashing (Argon2id) and JWT access-token helpers."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

#: Argon2id hasher with recommended parameters.
_password_hasher = PasswordHash.recommended()

#: A pre-computed hash used to keep login timing similar when the email is
#: unknown, mitigating straightforward user-enumeration timing attacks.
_DUMMY_HASH = _password_hasher.hash("finsage-dummy-password")


def hash_password(password: str) -> str:
    """Return an Argon2id hash for a plaintext password."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Safely verify a plaintext password against a stored hash."""
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except Exception:
        return False


def verify_dummy_password(plain_password: str) -> None:
    """Burn comparable CPU time when an account does not exist."""
    verify_password(plain_password, _DUMMY_HASH)


def create_access_token(
    subject: str | int,
    *,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT access token.

    ``subject`` becomes the ``sub`` claim and is always the user's id.
    """
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": "access",
        "iat": now,
        "exp": expire,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT. Raises ``jwt.InvalidTokenError`` on failure."""
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
