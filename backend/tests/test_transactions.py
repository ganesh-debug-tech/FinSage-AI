"""Transaction API tests: CRUD, filtering, pagination, isolation and categorisation."""

from app.core.constants import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES

REGISTER_PAYLOAD = {
    "name": "Asha Rao",
    "email": "asha@example.com",
    "password": "StrongPass1",
}


def register(client, email="asha@example.com", name="Asha Rao"):
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": email, "name": name},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def make_transaction(
    client,
    token,
    *,
    amount=250.0,
    transaction_type="expense",
    description="Uber ride to office",
    transaction_date="2026-12-01",
    category=None,
):
    payload = {
        "amount": amount,
        "transaction_type": transaction_type,
        "description": description,
        "transaction_date": transaction_date,
    }
    if category is not None:
        payload["category"] = category
    return client.post(
        "/transactions", json=payload, headers=auth_headers(token)
    )


# --- Auth and creation ----------------------------------------------------


def test_transactions_require_authentication(client):
    assert client.get("/transactions").status_code == 401
    assert client.post("/transactions", json={}).status_code == 401


def test_create_expense_auto_categorises(client):
    token = register(client)["access_token"]

    response = make_transaction(client, token, description="Uber ride to office")

    assert response.status_code == 201
    body = response.json()
    assert body["category"] == "Transportation"
    assert body["transaction_type"] == "expense"
    assert body["amount"] == 250.0


def test_auto_categorisation_examples(client):
    token = register(client)["access_token"]

    cases = [
        ("Zomato dinner with friends", "Food"),
        ("Electricity bill payment", "Utilities"),
        ("Netflix monthly subscription", "Entertainment"),
        ("Apollo pharmacy medicines", "Healthcare"),
        ("Udemy course purchase", "Education"),
        ("House rent for December", "Housing"),
        ("Indigo flight booking", "Travel"),
        ("Amazon laptop purchase", "Shopping"),
        ("Unknown random thing", "Other"),
    ]
    for description, expected in cases:
        response = make_transaction(client, token, description=description)
        assert response.status_code == 201, response.text
        assert response.json()["category"] == expected, description


def test_create_income_auto_categorises(client):
    token = register(client)["access_token"]

    response = make_transaction(
        client,
        token,
        amount=75000,
        transaction_type="income",
        description="Monthly salary credited",
    )

    assert response.status_code == 201
    assert response.json()["category"] == "Salary"
    assert response.json()["transaction_type"] == "income"


def test_explicit_category_is_normalised(client):
    token = register(client)["access_token"]

    response = make_transaction(
        client, token, description="Team lunch", category="food"
    )

    assert response.status_code == 201
    assert response.json()["category"] == "Food"


def test_invalid_category_is_rejected(client):
    token = register(client)["access_token"]

    response = make_transaction(
        client, token, description="Crypto purchase", category="Crypto"
    )

    assert response.status_code == 422
    assert "Invalid category" in response.json()["detail"]


def test_zero_or_negative_amount_is_rejected(client):
    token = register(client)["access_token"]

    for amount in (0, -100):
        response = make_transaction(client, token, amount=amount)
        assert response.status_code == 422


# --- Reading, filtering and pagination -----------------------------------


def test_list_is_scoped_to_current_user(client):
    first = register(client)
    second = register(client, email="ravi@example.com", name="Ravi Kumar")

    make_transaction(client, first["access_token"], description="Zomato lunch")
    make_transaction(
        client,
        first["access_token"],
        transaction_type="income",
        description="Monthly salary",
    )
    make_transaction(client, second["access_token"], description="Ola cab ride")

    first_list = client.get(
        "/transactions", headers=auth_headers(first["access_token"])
    ).json()
    second_list = client.get(
        "/transactions", headers=auth_headers(second["access_token"])
    ).json()

    assert first_list["total"] == 2
    assert second_list["total"] == 1
    assert second_list["items"][0]["category"] == "Transportation"
    assert first_list["items"][0]["user_id"] == first["user"]["id"]
    assert second_list["items"][0]["user_id"] == second["user"]["id"]


def test_filters_by_type_category_search_and_date(client):
    token = register(client)["access_token"]

    make_transaction(
        client, token, description="Zomato lunch", transaction_date="2026-11-15"
    )
    make_transaction(
        client,
        token,
        description="Uber ride",
        transaction_date="2026-12-01",
    )
    make_transaction(
        client,
        token,
        transaction_type="income",
        description="Monthly salary",
        transaction_date="2026-12-01",
    )

    headers = auth_headers(token)

    expenses = client.get(
        "/transactions", params={"transaction_type": "expense"}, headers=headers
    ).json()
    assert expenses["total"] == 2

    food = client.get(
        "/transactions", params={"category": "food"}, headers=headers
    ).json()
    assert food["total"] == 1
    assert food["items"][0]["description"] == "Zomato lunch"

    searched = client.get(
        "/transactions", params={"search": "uber"}, headers=headers
    ).json()
    assert searched["total"] == 1

    december = client.get(
        "/transactions",
        params={"start_date": "2026-12-01", "end_date": "2026-12-31"},
        headers=headers,
    ).json()
    assert december["total"] == 2

    november = client.get(
        "/transactions",
        params={"start_date": "2026-11-01", "end_date": "2026-11-30"},
        headers=headers,
    ).json()
    assert november["total"] == 1


def test_invalid_date_range_is_rejected(client):
    token = register(client)["access_token"]

    response = client.get(
        "/transactions",
        params={"start_date": "2026-12-31", "end_date": "2026-01-01"},
        headers=auth_headers(token),
    )

    assert response.status_code == 400


def test_pagination_reports_total_and_page(client):
    token = register(client)["access_token"]
    for index in range(5):
        make_transaction(
            client,
            token,
            description=f"Uber ride {index}",
            transaction_date=f"2026-12-0{index + 1}",
        )

    page = client.get(
        "/transactions",
        params={"limit": 2, "offset": 0},
        headers=auth_headers(token),
    ).json()
    next_page = client.get(
        "/transactions",
        params={"limit": 2, "offset": 2},
        headers=auth_headers(token),
    ).json()

    assert page["total"] == 5
    assert len(page["items"]) == 2
    assert len(next_page["items"]) == 2
    assert page["items"][0]["id"] != next_page["items"][0]["id"]


def test_categories_endpoint_returns_defaults_plus_income(client):
    token = register(client)["access_token"]

    response = client.get("/transactions/categories", headers=auth_headers(token))

    assert response.status_code == 200
    body = response.json()
    assert set(body["expense_categories"]) == set(DEFAULT_EXPENSE_CATEGORIES)
    assert set(body["income_categories"]) == set(DEFAULT_INCOME_CATEGORIES)


# --- Update and delete ----------------------------------------------------


def test_update_corrects_category_and_amount(client):
    token = register(client)["access_token"]
    created = make_transaction(
        client, token, description="Mystery purchase", category="Other"
    ).json()

    response = client.put(
        f"/transactions/{created['id']}",
        json={"category": "Shopping", "amount": 1999.5},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "Shopping"
    assert body["amount"] == 1999.5


def test_update_with_null_category_recategorises(client):
    token = register(client)["access_token"]
    created = make_transaction(
        client, token, description="Zomato dinner", category="Food"
    ).json()

    response = client.put(
        f"/transactions/{created['id']}",
        json={"category": None, "description": "Uber ride home"},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json()["category"] == "Transportation"


def test_other_users_transaction_is_invisible(client):
    first = register(client)
    second = register(client, email="ravi@example.com", name="Ravi Kumar")
    created = make_transaction(client, first["access_token"]).json()

    headers = auth_headers(second["access_token"])

    assert client.get(f"/transactions/{created['id']}", headers=headers).status_code == 404
    assert (
        client.put(
            f"/transactions/{created['id']}", json={"amount": 1}, headers=headers
        ).status_code
        == 404
    )
    assert client.delete(f"/transactions/{created['id']}", headers=headers).status_code == 404


def test_delete_transaction(client):
    token = register(client)["access_token"]
    created = make_transaction(client, token).json()
    headers = auth_headers(token)

    response = client.delete(f"/transactions/{created['id']}", headers=headers)

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/transactions/{created['id']}", headers=headers).status_code == 404

    remaining = client.get("/transactions", headers=headers).json()
    assert remaining["total"] == 0


def test_income_categories_are_validated_for_income(client):
    token = register(client)["access_token"]

    response = make_transaction(
        client,
        token,
        transaction_type="income",
        description="Food allowance",
        category="Food",
    )

    assert response.status_code == 422
