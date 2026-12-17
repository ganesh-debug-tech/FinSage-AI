"""CSV import/export and ML category-suggestion tests."""

REGISTER_PAYLOAD = {
    "name": "Import User",
    "email": "import@example.com",
    "password": "StrongPass1",
}


def register(client):
    response = client.post("/auth/register", json=REGISTER_PAYLOAD)
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_import_export_require_authentication(client):
    assert client.post("/transactions/import", json={}).status_code == 401
    assert client.get("/reports/transactions.csv").status_code == 401
    assert client.get("/transactions/suggest-category").status_code == 401


def test_csv_import_parses_and_categorises(client):
    token = register(client)
    csv_text = (
        "date,amount,description,type\n"
        "2026-12-01,250,Uber ride to office,expense\n"
        "2026-12-02,75000,Monthly salary,income\n"
        "not-a-date,100,Broken row,expense\n"
        "2026-12-03,-5,Negative amount,expense\n"
    )

    response = client.post(
        "/transactions/import",
        json={"csv_text": csv_text},
        headers=auth_headers(token),
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["imported"] == 2
    assert body["skipped"] == 2
    assert len(body["errors"]) == 2

    listed = client.get("/transactions", headers=auth_headers(token)).json()
    assert listed["total"] == 2
    categories = {item["category"] for item in listed["items"]}
    assert categories == {"Transportation", "Salary"}


def test_csv_import_reports_missing_columns(client):
    token = register(client)

    response = client.post(
        "/transactions/import",
        json={"csv_text": "foo,bar\n1,2\n"},
        headers=auth_headers(token),
    )

    assert response.status_code == 422
    assert "missing column" in response.json()["detail"].lower()


def test_csv_export_streams_transactions(client):
    token = register(client)
    client.post(
        "/transactions",
        json={
            "amount": 250,
            "transaction_type": "expense",
            "description": "Uber ride",
            "transaction_date": "2026-12-01",
        },
        headers=auth_headers(token),
    )

    response = client.get(
        "/reports/transactions.csv", headers=auth_headers(token)
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment" in response.headers["content-disposition"]
    lines = response.text.strip().splitlines()
    assert lines[0] == "id,date,type,category,description,amount"
    assert len(lines) == 2
    assert "Uber ride" in lines[1]


def test_suggest_category_uses_keywords(client):
    token = register(client)

    response = client.get(
        "/transactions/suggest-category",
        params={"description": "Uber ride to office"},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "Transportation"
    assert body["method"] == "keyword"


def test_suggest_category_learns_from_history(client):
    token = register(client)
    for _ in range(3):
        client.post(
            "/transactions",
            json={
                "amount": 100,
                "transaction_type": "expense",
                "category": "Shopping",
                "description": "Zephyr mart purchase",
                "transaction_date": "2026-12-01",
            },
            headers=auth_headers(token),
        )

    response = client.get(
        "/transactions/suggest-category",
        params={"description": "Zephyr mart"},
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "Shopping"
    assert body["method"] == "model"
    assert body["confidence"] > 0.6


def test_budget_suggestions_from_history(client):
    from datetime import date

    token = register(client)
    today = date.today()
    for months_ago in (2, 1, 0):
        index = today.year * 12 + (today.month - 1) - months_ago
        when = date(index // 12, index % 12 + 1, 5)
        client.post(
            "/transactions",
            json={
                "amount": 3000,
                "transaction_type": "expense",
                "category": "Food",
                "description": "Groceries",
                "transaction_date": when.isoformat(),
            },
            headers=auth_headers(token),
        )

    response = client.get(
        "/budgets/suggestions",
        params={"months": 3},
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["items"][0]["category"] == "Food"
    assert body["items"][0]["average_monthly_spend"] == 3000.0
    assert body["items"][0]["recommended_limit"] == 3200.0
