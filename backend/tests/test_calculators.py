"""Calculator API tests: SIP, debt payoff and round-up savings."""

REGISTER_PAYLOAD = {
    "name": "Calc User",
    "email": "calc@example.com",
    "password": "StrongPass1",
}


def register(client):
    response = client.post("/auth/register", json=REGISTER_PAYLOAD)
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_calculators_require_authentication(client):
    assert client.post("/calculators/sip", json={}).status_code == 401
    assert client.post("/calculators/debt-payoff", json={}).status_code == 401
    assert client.post("/calculators/round-up", json={}).status_code == 401


def test_sip_future_value(client):
    token = register(client)

    response = client.post(
        "/calculators/sip",
        json={
            "monthly_investment": 10000,
            "annual_return_rate": 12,
            "years": 1,
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["invested"] == 120000.0
    assert abs(body["future_value"] - 126825.03) <= 0.05
    assert abs(body["estimated_gains"] - 6825.03) <= 0.05
    assert len(body["schedule"]) == 1
    assert body["schedule"][0]["year"] == 1


def test_sip_zero_return_equals_invested(client):
    token = register(client)

    body = client.post(
        "/calculators/sip",
        json={"monthly_investment": 5000, "annual_return_rate": 0, "years": 2},
        headers=auth_headers(token),
    ).json()

    assert body["invested"] == 120000.0
    assert body["future_value"] == 120000.0
    assert body["estimated_gains"] == 0.0


def test_debt_payoff_zero_interest(client):
    token = register(client)

    response = client.post(
        "/calculators/debt-payoff",
        json={
            "debts": [
                {
                    "name": "Student loan",
                    "balance": 12000,
                    "annual_interest_rate": 0,
                    "minimum_payment": 1000,
                }
            ],
            "extra_monthly_payment": 0,
            "strategy": "avalanche",
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["months_to_debt_free"] == 12
    assert body["total_interest_paid"] == 0.0
    assert body["total_paid"] == 12000.0
    assert body["payoff_order"] == ["Student loan"]


def test_debt_payoff_requires_valid_strategy(client):
    token = register(client)

    response = client.post(
        "/calculators/debt-payoff",
        json={
            "debts": [
                {
                    "name": "Card",
                    "balance": 5000,
                    "annual_interest_rate": 18,
                    "minimum_payment": 500,
                }
            ],
            "strategy": "random",
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 422


def test_round_up_savings(client):
    token = register(client)

    response = client.post(
        "/calculators/round-up",
        json={
            "transaction_amounts": [12.3, 45.6, 99.99],
            "months": 12,
            "round_to": 10,
            "annual_return_rate": 0,
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["monthly_roundup"] == 12.11
    assert body["total_saved"] == 145.32
    assert body["projected_value"] == 145.32
    assert body["estimated_gains"] == 0.0


def test_round_up_rejects_non_positive_amounts(client):
    token = register(client)

    response = client.post(
        "/calculators/round-up",
        json={"transaction_amounts": [10, -5], "months": 6},
        headers=auth_headers(token),
    )

    assert response.status_code == 422
