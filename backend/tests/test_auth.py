"""Authentication tests: registration, login, JWT and authorization."""

from datetime import timedelta

from sqlalchemy import select

from app.core.constants import DEFAULT_EXPENSE_CATEGORIES
from app.core.security import create_access_token
from app.models import ExpenseCategory, User

VALID_PAYLOAD = {
    "name": "Asha Rao",
    "email": "asha@example.com",
    "password": "StrongPass1",
}


def register(client, **overrides):
    payload = {**VALID_PAYLOAD, **overrides}
    return client.post("/auth/register", json=payload)


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# --- Registration ---------------------------------------------------------


def test_register_returns_token_and_public_user(client):
    response = register(client)
    assert response.status_code == 201

    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert body["access_token"]
    assert body["user"]["email"] == "asha@example.com"
    assert body["user"]["name"] == "Asha Rao"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]


def test_password_is_hashed_with_argon2(client, db_session):
    response = register(client)
    user = db_session.get(User, response.json()["user"]["id"])

    assert user is not None
    assert user.password_hash != VALID_PAYLOAD["password"]
    assert user.password_hash.startswith("$argon2")


def test_default_expense_categories_are_seeded(client, db_session):
    response = register(client)
    user_id = response.json()["user"]["id"]

    names = db_session.scalars(
        select(ExpenseCategory.category_name).where(
            ExpenseCategory.user_id == user_id
        )
    ).all()

    assert set(names) == set(DEFAULT_EXPENSE_CATEGORIES)
    assert len(names) == len(DEFAULT_EXPENSE_CATEGORIES)


def test_duplicate_email_is_rejected_case_insensitively(client):
    assert register(client).status_code == 201

    response = register(client, email="ASHA@EXAMPLE.COM")
    assert response.status_code == 409


def test_short_password_is_rejected(client):
    response = register(client, password="short")
    assert response.status_code == 422


def test_invalid_email_is_rejected(client):
    response = register(client, email="not-an-email")
    assert response.status_code == 422


# --- Login ----------------------------------------------------------------


def test_login_with_valid_credentials(client):
    register(client)

    response = client.post(
        "/auth/login",
        json={"email": "asha@example.com", "password": "StrongPass1"},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_accepts_different_email_case(client):
    register(client)

    response = client.post(
        "/auth/login",
        json={"email": "ASHA@Example.com", "password": "StrongPass1"},
    )
    assert response.status_code == 200


def test_login_with_wrong_password_returns_generic_error(client):
    register(client)

    response = client.post(
        "/auth/login",
        json={"email": "asha@example.com", "password": "WrongPass1"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_with_unknown_email_returns_same_message(client):
    response = client.post(
        "/auth/login",
        json={"email": "nobody@example.com", "password": "Whatever1"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


# --- Protected routes -----------------------------------------------------


def test_me_requires_authentication(client):
    assert client.get("/auth/me").status_code == 401


def test_me_returns_authenticated_user(client):
    token = register(client).json()["access_token"]

    response = client.get("/auth/me", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["email"] == "asha@example.com"


def test_malformed_token_is_rejected(client):
    response = client.get(
        "/auth/me", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


def test_expired_token_is_rejected(client):
    token = create_access_token(1, expires_delta=timedelta(seconds=-5))

    response = client.get("/auth/me", headers=auth_header(token))
    assert response.status_code == 401


def test_logout_requires_token_and_returns_message(client):
    assert client.post("/auth/logout").status_code == 401

    token = register(client).json()["access_token"]
    response = client.post("/auth/logout", headers=auth_header(token))

    assert response.status_code == 200
    assert "Logged out" in response.json()["message"]


def test_tokens_resolve_to_their_own_user(client):
    first = register(client).json()
    second = register(client, email="ravi@example.com").json()

    assert first["user"]["id"] != second["user"]["id"]

    me_first = client.get(
        "/auth/me", headers=auth_header(first["access_token"])
    ).json()
    me_second = client.get(
        "/auth/me", headers=auth_header(second["access_token"])
    ).json()

    assert me_first["id"] == first["user"]["id"]
    assert me_second["id"] == second["user"]["id"]
    assert me_first["email"] != me_second["email"]
