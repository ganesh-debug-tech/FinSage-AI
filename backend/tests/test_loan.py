"""Loan/EMI calculator API tests: auth, maths, schedule and validation."""

REGISTER_PAYLOAD = {
    "name": "Loan User",
    "email": "loans@example.com",
    "password": "StrongPass1",
}


def register(client, email="loans@example.com", name="Loan User"):
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": email, "name": name},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def calculate(client, token, **overrides):
    payload = {
        "principal": 100000,
        "annual_interest_rate": 12,
        "tenure_months": 12,
        **overrides,
    }
    return client.post("/loans/emi", json=payload, headers=auth_headers(token))


def test_emi_requires_authentication(client):
    response = client.post(
        "/loans/emi",
        json={
            "principal": 100000,
            "annual_interest_rate": 12,
            "tenure_months": 12,
        },
    )
    assert response.status_code == 401


def test_emi_matches_standard_formula(client):
    token = register(client)

    response = calculate(client, token)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["emi"] == 8884.88
    assert body["total_interest"] == 6618.53
    assert body["total_payment"] == 106618.53
    assert body["principal"] == 100000.0
    assert body["annual_interest_rate"] == 12.0
    assert body["tenure_months"] == 12
    assert body["currency"] == "INR"


def test_amortization_schedule_is_consistent(client):
    token = register(client)
    body = calculate(client, token).json()

    schedule = body["amortization_schedule"]
    assert len(schedule) == 12
    assert schedule[0]["month"] == 1
    assert schedule[0]["interest"] == 1000.0
    assert schedule[0]["principal"] == 7884.88
    assert schedule[-1]["closing_balance"] == 0.0

    for index, row in enumerate(schedule):
        assert round(row["opening_balance"] - row["principal"], 2) == row[
            "closing_balance"
        ]
        if index > 0:
            assert row["opening_balance"] == schedule[index - 1]["closing_balance"]

    assert round(sum(row["principal"] for row in schedule), 2) == 100000.0
    assert round(sum(row["interest"] for row in schedule), 2) == body["total_interest"]


def test_zero_interest_loan_splits_principal_evenly(client):
    token = register(client)

    response = calculate(
        client,
        token,
        principal=12000,
        annual_interest_rate=0,
        tenure_months=12,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["emi"] == 1000.0
    assert body["total_interest"] == 0.0
    assert body["total_payment"] == 12000.0
    assert all(row["interest"] == 0.0 for row in body["amortization_schedule"])


def test_emi_rejects_invalid_inputs(client):
    token = register(client)
    headers = auth_headers(token)

    for payload in (
        {"principal": 0, "annual_interest_rate": 10, "tenure_months": 12},
        {"principal": -1000, "annual_interest_rate": 10, "tenure_months": 12},
        {"principal": 100000, "annual_interest_rate": -1, "tenure_months": 12},
        {"principal": 100000, "annual_interest_rate": 101, "tenure_months": 12},
        {"principal": 100000, "annual_interest_rate": 10, "tenure_months": 0},
        {"principal": 100000, "annual_interest_rate": 10, "tenure_months": 601},
    ):
        assert (
            client.post("/loans/emi", json=payload, headers=headers).status_code
            == 422
        )
