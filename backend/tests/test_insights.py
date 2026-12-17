"""Insights API tests: forecast, anomalies, health score, subscriptions."""

from datetime import date, timedelta

REGISTER_PAYLOAD = {
    "name": "Insight User",
    "email": "insights@example.com",
    "password": "StrongPass1",
}


def register(client, email="insights@example.com", name="Insight User"):
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": email, "name": name},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def month_day(months_ago: int, day: int) -> date:
    today = date.today()
    index = today.year * 12 + (today.month - 1) - months_ago
    return date(index // 12, index % 12 + 1, day)


def add_transaction(
    client,
    token,
    *,
    amount,
    category,
    description,
    when,
    transaction_type="expense",
):
    response = client.post(
        "/transactions",
        json={
            "amount": amount,
            "transaction_type": transaction_type,
            "category": category,
            "description": description,
            "transaction_date": when.isoformat(),
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text


def test_insights_require_authentication(client):
    for path in (
        "/analytics/forecast",
        "/analytics/anomalies",
        "/analytics/health",
        "/analytics/subscriptions",
        "/reports/monthly",
    ):
        assert client.get(path).status_code == 401


def test_forecast_projects_next_month(client):
    token = register(client)
    for months_ago in range(6, 0, -1):
        add_transaction(
            client,
            token,
            amount=1000 * (7 - months_ago),
            category="Food",
            description="Monthly groceries",
            when=month_day(months_ago, 15),
        )

    response = client.get("/analytics/forecast", headers=auth_headers(token))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["method"] == "linear_trend_plus_moving_average"
    assert len(body["history"]) == 6
    assert body["projected_expenses"] > 0
    assert body["categories"][0]["category"] == "Food"
    assert body["projected_net_savings"] == -body["projected_expenses"]


def test_anomalies_flag_unusual_expense(client):
    token = register(client)
    add_transaction(
        client, token, amount=400, category="Food", description="Lunch",
        when=month_day(1, 10),
    )
    add_transaction(
        client, token, amount=600, category="Food", description="Dinner",
        when=month_day(2, 10),
    )
    today = date.today()
    add_transaction(
        client, token, amount=5000, category="Food", description="Party",
        when=date(today.year, today.month, min(today.day, 28)),
    )

    response = client.get("/analytics/anomalies", headers=auth_headers(token))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["items"], body
    anomaly = body["items"][0]
    assert anomaly["category"] == "Food"
    assert anomaly["amount"] == 5000.0
    assert anomaly["z_score"] >= 2.0
    assert "Food" in anomaly["reason"]


def test_health_score_returns_components(client):
    token = register(client)
    today = date.today()
    add_transaction(
        client, token, amount=100000, category="Salary", description="Salary",
        when=date(today.year, today.month, 1), transaction_type="income",
    )
    add_transaction(
        client, token, amount=20000, category="Food", description="Groceries",
        when=date(today.year, today.month, min(today.day, 28)),
    )
    client.post(
        "/budgets",
        json={
            "category": "Food",
            "monthly_limit": 25000,
            "month": today.month,
            "year": today.year,
        },
        headers=auth_headers(token),
    )
    client.post(
        "/goals",
        json={
            "goal_name": "Emergency fund",
            "target_amount": 100000,
            "current_amount": 50000,
            "target_date": (today + timedelta(days=180)).isoformat(),
        },
        headers=auth_headers(token),
    )

    response = client.get("/analytics/health", headers=auth_headers(token))

    assert response.status_code == 200, response.text
    body = response.json()
    assert 0 <= body["score"] <= 100
    assert body["grade"] in {"Excellent", "Good", "Fair", "Needs attention"}
    assert len(body["components"]) == 5
    assert sum(component["max_score"] for component in body["components"]) == 100
    assert "financial health score" in body["summary"].lower()


def test_subscriptions_detect_recurring_payments(client):
    token = register(client)
    today = date.today()
    for offset in (60, 30, 0):
        add_transaction(
            client,
            token,
            amount=649,
            category="Entertainment",
            description="Netflix monthly",
            when=today - timedelta(days=offset),
        )

    response = client.get("/analytics/subscriptions", headers=auth_headers(token))

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert item["frequency"] == "Monthly"
    assert item["occurrences"] == 3
    assert item["average_amount"] == 649.0
    assert body["monthly_total"] == 649.0


def test_monthly_report_combines_metrics(client):
    token = register(client)
    today = date.today()
    add_transaction(
        client, token, amount=50000, category="Salary", description="Salary",
        when=date(today.year, today.month, 1), transaction_type="income",
    )
    add_transaction(
        client, token, amount=5000, category="Food", description="Groceries",
        when=date(today.year, today.month, min(today.day, 28)),
    )

    response = client.get("/reports/monthly", headers=auth_headers(token))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total_income"] == 50000.0
    assert body["total_expenses"] == 5000.0
    assert body["net_savings"] == 45000.0
    assert body["top_category"] == "Food"
    assert "financial health score" in body["summary_text"].lower()
    assert "projected" in body["summary_text"].lower()
