"""Budget API tests: spending comparison, validation, isolation and CRUD."""

from datetime import date, timedelta

REGISTER_PAYLOAD = {
    "name": "Budget User",
    "email": "budgets@example.com",
    "password": "StrongPass1",
}


def register(client, email="budgets@example.com", name="Budget User"):
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": email, "name": name},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def add_transaction(
    client,
    token,
    *,
    amount,
    transaction_type="expense",
    category,
    when=None,
):
    response = client.post(
        "/transactions",
        json={
            "amount": amount,
            "transaction_type": transaction_type,
            "category": category,
            "description": "budget test",
            "transaction_date": (when or date.today()).isoformat(),
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text


def make_budget(
    client,
    token,
    *,
    category,
    monthly_limit,
    when=None,
):
    period = when or date.today()
    return client.post(
        "/budgets",
        json={
            "category": category,
            "monthly_limit": monthly_limit,
            "month": period.month,
            "year": period.year,
        },
        headers=auth_headers(token),
    )


def test_budget_endpoints_require_authentication(client):
    assert client.get("/budgets").status_code == 401
    assert client.post("/budgets", json={}).status_code == 401


def test_create_budget_compares_spending(client):
    token = register(client)
    add_transaction(client, token, amount=8000, category="Food")
    add_transaction(client, token, amount=12000, category="Transportation")
    add_transaction(
        client, token, amount=99999, category="Salary", transaction_type="income"
    )
    add_transaction(
        client, token, amount=50000, category="Other", transaction_type="income"
    )
    add_transaction(client, token, amount=3000, category="Other")

    food = make_budget(client, token, category="Food", monthly_limit=10000)
    transport = make_budget(
        client, token, category="Transportation", monthly_limit=10000
    )
    other = make_budget(client, token, category="Other", monthly_limit=10000)

    assert food.status_code == 201, food.text
    food_body = food.json()
    assert food_body["spent"] == 8000.0
    assert food_body["remaining"] == 2000.0
    assert food_body["percentage_used"] == 80.0
    assert food_body["status"] == "warning"

    assert transport.status_code == 201, transport.text
    transport_body = transport.json()
    assert transport_body["spent"] == 12000.0
    assert transport_body["remaining"] == -2000.0
    assert transport_body["percentage_used"] == 120.0
    assert transport_body["status"] == "exceeded"

    assert other.status_code == 201, other.text
    assert other.json()["spent"] == 3000.0


def test_list_budgets_returns_totals_and_sorted_items(client):
    token = register(client)
    add_transaction(client, token, amount=8000, category="Food")
    add_transaction(client, token, amount=12000, category="Transportation")
    make_budget(client, token, category="Transportation", monthly_limit=10000)
    make_budget(client, token, category="Food", monthly_limit=10000)

    response = client.get("/budgets", headers=auth_headers(token))

    assert response.status_code == 200
    body = response.json()
    assert [item["category"] for item in body["items"]] == [
        "Food",
        "Transportation",
    ]
    assert body["total_limit"] == 20000.0
    assert body["total_spent"] == 20000.0
    assert body["total_remaining"] == 0.0
    assert body["overall_percentage_used"] == 100.0


def test_budget_duplicate_category_is_rejected_case_insensitively(client):
    token = register(client)
    first = make_budget(client, token, category="Food", monthly_limit=10000)
    assert first.status_code == 201

    duplicate = make_budget(client, token, category="food", monthly_limit=5000)

    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]


def test_budget_invalid_category_is_rejected(client):
    token = register(client)

    response = make_budget(client, token, category="Crypto", monthly_limit=1000)

    assert response.status_code == 422
    assert "Invalid category" in response.json()["detail"]


def test_update_and_delete_budget(client):
    token = register(client)
    add_transaction(client, token, amount=8000, category="Food")
    created = make_budget(client, token, category="Food", monthly_limit=10000).json()

    updated = client.put(
        f"/budgets/{created['id']}",
        json={"monthly_limit": 20000},
        headers=auth_headers(token),
    )
    assert updated.status_code == 200
    assert updated.json()["monthly_limit"] == 20000.0
    assert updated.json()["percentage_used"] == 40.0
    assert updated.json()["status"] == "ok"

    renamed = client.put(
        f"/budgets/{created['id']}",
        json={"category": "Shopping"},
        headers=auth_headers(token),
    )
    assert renamed.status_code == 200
    assert renamed.json()["category"] == "Shopping"
    assert renamed.json()["spent"] == 0.0

    deleted = client.delete(
        f"/budgets/{created['id']}", headers=auth_headers(token)
    )
    assert deleted.status_code == 204
    assert client.get(
        f"/budgets/{created['id']}", headers=auth_headers(token)
    ).status_code == 404


def test_update_to_duplicate_category_conflicts(client):
    token = register(client)
    make_budget(client, token, category="Food", monthly_limit=10000)
    shopping = make_budget(
        client, token, category="Shopping", monthly_limit=10000
    ).json()

    response = client.put(
        f"/budgets/{shopping['id']}",
        json={"category": "Food"},
        headers=auth_headers(token),
    )

    assert response.status_code == 409


def test_budgets_are_scoped_per_user_and_per_month(client):
    token = register(client, email="owner@example.com", name="Owner")
    other = register(client, email="intruder@example.com", name="Intruder")
    add_transaction(client, token, amount=5000, category="Food")
    created = make_budget(
        client, token, category="Food", monthly_limit=10000
    ).json()

    assert client.get("/budgets", headers=auth_headers(other)).json()["items"] == []
    assert client.get(
        f"/budgets/{created['id']}", headers=auth_headers(other)
    ).status_code == 404
    assert client.delete(
        f"/budgets/{created['id']}", headers=auth_headers(other)
    ).status_code == 404

    previous = date.today().replace(day=1) - timedelta(days=1)
    make_budget(
        client, token, category="Housing", monthly_limit=15000, when=previous
    )
    current_list = client.get("/budgets", headers=auth_headers(token)).json()
    previous_list = client.get(
        "/budgets",
        params={"month": previous.month, "year": previous.year},
        headers=auth_headers(token),
    ).json()
    assert [item["category"] for item in current_list["items"]] == ["Food"]
    assert [item["category"] for item in previous_list["items"]] == ["Housing"]


def test_budget_validation_errors(client):
    token = register(client)
    headers = auth_headers(token)

    assert client.post(
        "/budgets",
        json={"category": "Food", "monthly_limit": 0, "month": 1, "year": 2026},
        headers=headers,
    ).status_code == 422
    assert client.post(
        "/budgets",
        json={"category": "Food", "monthly_limit": 100, "month": 13, "year": 2026},
        headers=headers,
    ).status_code == 422
    assert client.post(
        "/budgets",
        json={"category": "Food", "monthly_limit": 100, "month": 1, "year": 1999},
        headers=headers,
    ).status_code == 422
    assert client.post(
        "/budgets",
        json={"category": "   ", "monthly_limit": 100, "month": 1, "year": 2026},
        headers=headers,
    ).status_code == 422
