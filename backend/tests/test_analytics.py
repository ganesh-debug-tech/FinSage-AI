"""Dashboard and analytics tests: totals, comparisons, series and isolation."""

from datetime import date, timedelta

REGISTER_PAYLOAD = {
    "name": "Dashboard User",
    "email": "dashboard@example.com",
    "password": "StrongPass1",
}


def register(client, email="dashboard@example.com", name="Dashboard User"):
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
    transaction_type,
    transaction_date,
    category,
    description="test transaction",
):
    response = client.post(
        "/transactions",
        json={
            "amount": amount,
            "transaction_type": transaction_type,
            "category": category,
            "description": description,
            "transaction_date": transaction_date.isoformat(),
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def month_start(value: date) -> date:
    return value.replace(day=1)


def previous_month_start(value: date) -> date:
    return month_start(month_start(value) - timedelta(days=1))


def seed_current_and_previous(client, token):
    today = date.today()
    previous = previous_month_start(today)

    add_transaction(
        client, token,
        amount=100000, transaction_type="income",
        transaction_date=today, category="Salary", description="Monthly salary",
    )
    add_transaction(
        client, token,
        amount=20000, transaction_type="expense",
        transaction_date=today, category="Food", description="Groceries",
    )
    add_transaction(
        client, token,
        amount=5000, transaction_type="expense",
        transaction_date=today, category="Transportation", description="Metro card",
    )
    add_transaction(
        client, token,
        amount=50000, transaction_type="income",
        transaction_date=previous.replace(day=15), category="Salary",
        description="Previous salary",
    )
    add_transaction(
        client, token,
        amount=30000, transaction_type="expense",
        transaction_date=previous.replace(day=10), category="Housing",
        description="Previous rent",
    )
    return today, previous


def test_dashboard_and_analytics_require_authentication(client):
    for path in (
        "/dashboard/summary",
        "/dashboard/charts",
        "/analytics/monthly",
        "/analytics/categories",
    ):
        assert client.get(path).status_code == 401


def test_summary_current_month_and_comparison(client):
    token = register(client)
    seed_current_and_previous(client, token)

    response = client.get("/dashboard/summary", headers=auth_headers(token))

    assert response.status_code == 200
    body = response.json()
    assert body["total_income"] == 100000.0
    assert body["total_expenses"] == 25000.0
    assert body["net_savings"] == 75000.0
    assert body["savings_rate"] == 75.0
    assert body["transaction_count"] == 3
    assert body["currency"] == "INR"

    previous = body["previous_month"]
    assert previous["total_income"] == 50000.0
    assert previous["total_expenses"] == 30000.0
    assert previous["net_savings"] == 20000.0
    assert previous["savings_rate"] == 40.0
    assert previous["transaction_count"] == 2

    assert body["income_change"] == {"amount": 50000.0, "percentage": 100.0}
    assert body["expense_change"] == {"amount": -5000.0, "percentage": -16.7}

    top = body["top_expense_category"]
    assert top["category"] == "Food"
    assert top["amount"] == 20000.0
    assert top["percentage"] == 80.0
    assert top["transaction_count"] == 1


def test_summary_empty_month_returns_zeros(client):
    token = register(client)

    response = client.get(
        "/dashboard/summary",
        params={"month": 1, "year": 2000},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_income"] == 0.0
    assert body["total_expenses"] == 0.0
    assert body["net_savings"] == 0.0
    assert body["savings_rate"] == 0.0
    assert body["transaction_count"] == 0
    assert body["top_expense_category"] is None
    assert body["income_change"]["percentage"] is None


def test_summary_is_scoped_per_user(client):
    token = register(client, email="first@example.com", name="First User")
    other_token = register(client, email="second@example.com", name="Second User")

    add_transaction(
        client, token,
        amount=1000, transaction_type="expense",
        transaction_date=date.today(), category="Food",
    )
    add_transaction(
        client, other_token,
        amount=999999, transaction_type="expense",
        transaction_date=date.today(), category="Shopping",
    )

    body = client.get("/dashboard/summary", headers=auth_headers(token)).json()
    other = client.get(
        "/dashboard/summary", headers=auth_headers(other_token)
    ).json()

    assert body["total_expenses"] == 1000.0
    assert other["total_expenses"] == 999999.0


def test_monthly_series_orders_months_oldest_first(client):
    token = register(client)
    today, _ = seed_current_and_previous(client, token)

    response = client.get(
        "/analytics/monthly", params={"months": 6}, headers=auth_headers(token)
    )

    assert response.status_code == 200
    body = response.json()
    points = body["points"]
    assert len(points) == 6
    assert body["end_month"] == today.month
    assert body["end_year"] == today.year
    assert points[-1]["month"] == today.month
    assert points[-1]["total_income"] == 100000.0
    assert points[-1]["total_expenses"] == 25000.0
    assert points[-1]["net_savings"] == 75000.0
    assert points[-2]["total_income"] == 50000.0
    assert points[-2]["total_expenses"] == 30000.0
    assert points[-1]["label"].startswith(today.strftime("%b"))


def test_category_breakdown_sorted_with_percentages(client):
    token = register(client)
    seed_current_and_previous(client, token)

    expenses = client.get(
        "/analytics/categories", headers=auth_headers(token)
    ).json()
    assert expenses["transaction_type"] == "expense"
    assert expenses["total"] == 25000.0
    categories = [item["category"] for item in expenses["items"]]
    assert categories == ["Food", "Transportation"]
    assert expenses["items"][0]["percentage"] == 80.0
    assert expenses["items"][1]["percentage"] == 20.0

    income = client.get(
        "/analytics/categories",
        params={"transaction_type": "income"},
        headers=auth_headers(token),
    ).json()
    assert income["total"] == 100000.0
    assert income["items"][0]["category"] == "Salary"


def test_dashboard_charts_compose_trend_and_categories(client):
    token = register(client)
    seed_current_and_previous(client, token)

    response = client.get("/dashboard/charts", headers=auth_headers(token))

    assert response.status_code == 200
    body = response.json()
    assert len(body["monthly_trend"]) == 6
    assert body["total_expenses"] == 25000.0
    assert [item["category"] for item in body["category_breakdown"]] == [
        "Food",
        "Transportation",
    ]


def test_explicit_period_selects_previous_month(client):
    token = register(client)
    _, previous = seed_current_and_previous(client, token)

    response = client.get(
        "/dashboard/summary",
        params={"month": previous.month, "year": previous.year},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["month"] == previous.month
    assert body["year"] == previous.year
    assert body["total_income"] == 50000.0
    assert body["total_expenses"] == 30000.0
    two_months_back = previous_month_start(previous)
    assert body["previous_month"]["month"] == two_months_back.month
    assert body["previous_month"]["total_income"] == 0.0


def test_invalid_period_parameters_are_rejected(client):
    token = register(client)
    headers = auth_headers(token)

    assert client.get(
        "/dashboard/summary", params={"month": 13}, headers=headers
    ).status_code == 422
    assert client.get(
        "/dashboard/charts", params={"year": 1990}, headers=headers
    ).status_code == 422
    assert client.get(
        "/analytics/monthly", params={"months": 0}, headers=headers
    ).status_code == 422
    assert client.get(
        "/analytics/categories",
        params={"transaction_type": "transfer"},
        headers=headers,
    ).status_code == 422
