"""Authentication endpoints: demo session, register, login, profile and logout."""

import secrets

from fastapi import APIRouter, HTTPException, status

from app.core.config import settings
from app.core.dependencies import CurrentUser, DBSession
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import (
    MessageResponse,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.user_service import (
    EmailAlreadyRegisteredError,
    authenticate_user,
    create_user,
    get_user_by_email,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

#: Fixed account used by the frontend when authentication screens are disabled.
DEMO_EMAIL = "demo@finsage-demo.com"
DEMO_NAME = "Demo User"


def _token_response(user: User) -> TokenResponse:
    token = create_access_token(user.id, extra_claims={"email": user.email})
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/demo",
    response_model=TokenResponse,
    summary="Open the app with a shared demo account",
)
def demo_login(db: DBSession) -> TokenResponse:
    """Return a token for the demo account, creating it on first use."""
    user = get_user_by_email(db, DEMO_EMAIL)
    if user is None:
        try:
            user = create_user(
                db,
                name=DEMO_NAME,
                email=DEMO_EMAIL,
                password=secrets.token_urlsafe(32),
            )
        except EmailAlreadyRegisteredError:
            user = get_user_by_email(db, DEMO_EMAIL)
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Unable to open the demo session",
                ) from None
    return _token_response(user)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
    responses={409: {"description": "Email already registered"}},
)
def register(payload: UserRegister, db: DBSession) -> TokenResponse:
    """Register a user, seed default categories and return a JWT."""
    try:
        user = create_user(
            db,
            name=payload.name,
            email=payload.email,
            password=payload.password,
        )
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from None
    return _token_response(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email and password",
    responses={401: {"description": "Invalid credentials"}},
)
def login(payload: UserLogin, db: DBSession) -> TokenResponse:
    """Verify credentials and return a JWT access token."""
    user = authenticate_user(db, email=payload.email, password=payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _token_response(user)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the authenticated user's profile",
    responses={401: {"description": "Missing or invalid token"}},
)
def read_current_user(current_user: CurrentUser) -> UserResponse:
    """Return the profile of the user identified by the JWT."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out (client discards the token)",
    responses={401: {"description": "Missing or invalid token"}},
)
def logout(current_user: CurrentUser) -> MessageResponse:
    """Stateless JWT logout: the client must discard its token.

    JWT access tokens cannot be revoked server-side without a token store; the
    frontend removes the token from storage on logout.
    """
    return MessageResponse(message="Logged out successfully. Discard the token on the client.")
