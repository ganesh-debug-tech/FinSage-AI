"""Chatbot tests for EMI and affordability intents."""

from datetime import date

REGISTER_PAYLOAD = {
    "name": "Chat User",
    "email": "chatx@example.com",
    "password": "StrongPass1",
}


def register(client):
    response = client.post("/auth/register", json=REGISTER_PAYLOAD)
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def ask(client, token, question):
    response = client.post(
        "/chat",
        json={"question": question},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_emi_intent_computes_payment(client):
    token = register(client)

    body = ask(client, token, "EMI for a 3 lakh loan at 12% for 1 year?")

    assert body["intent"] == "emi"
    assert "26,654.64" in body["answer"]
    assert "300,000.00" in body["answer"]


def test_emi_intent_asks_for_amount(client):
    token = register(client)

    body = ask(client, token, "What is the EMI?")

    assert body["intent"] == "emi"
    assert "loan amount" in body["answer"].lower()


def test_affordability_intent_uses_surplus(client):
    token = register(client)
    today = date.today()
    client.post(
        "/transactions",
        json={
            "amount": 100000,
            "transaction_type": "income",
            "category": "Salary",
            "description": "Salary",
            "transaction_date": date(today.year, today.month, 1).isoformat(),
        },
        headers=auth_headers(token),
    )
    client.post(
        "/transactions",
        json={
            "amount": 20000,
            "transaction_type": "expense",
            "category": "Food",
            "description": "Groceries",
            "transaction_date": date(
                today.year, today.month, min(today.day, 28)
            ).isoformat(),
        },
        headers=auth_headers(token),
    )

    body = ask(client, token, "Can I afford a 50000 purchase this month?")

    assert body["intent"] == "affordability"
    assert "50,000.00" in body["answer"]
    assert "30,000.00" in body["answer"]
