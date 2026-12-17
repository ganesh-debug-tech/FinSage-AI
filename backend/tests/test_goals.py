"""Savings goal API tests: progress metrics, status lifecycle and isolation."""

from datetime import date, timedelta

REGISTER_PAYLOAD = {
    "name": "Goal User",
    "email": "goals@example.com",
    "password": "StrongPass1",
}


def register(client, email="goals@example.com", name="Goal User"):
    response = client.post(
        "/auth/register",
        json={**REGISTER_PAYLOAD, "email": email, "name": name},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def make_goal(
    client,
    token,
    *,
    name="New laptop",
    target=30000,
    current=0,
    target_date=None,
):
    return client.post(
        "/goals",
        json={
            "goal_name": name,
            "target_amount": target,
            "current_amount": current,
            "target_date": (target_date or date.today() + timedelta(days=90)).isoformat(),
        },
        headers=auth_headers(token),
    )


def test_goal_endpoints_require_authentication(client):
    assert client.get("/goals").status_code == 401
    assert client.post("/goals", json={}).status_code == 401


def test_create_goal_progress_and_suggestion(client):
    token = register(client)

    response = make_goal(client, token)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["target_amount"] == 30000.0
    assert body["current_amount"] == 0.0
    assert body["remaining_amount"] == 30000.0
    assert body["progress_percentage"] == 0.0
    assert body["days_remaining"] == 90
    assert body["months_remaining"] == 3
    assert body["suggested_monthly_savings"] == 10000.0
    assert body["status"] == "active"


def test_goal_progress_updates_and_completes(client):
    token = register(client)
    goal = make_goal(client, token).json()

    halfway = client.put(
        f"/goals/{goal['id']}",
        json={"current_amount": 15000},
        headers=auth_headers(token),
    )
    assert halfway.status_code == 200
    body = halfway.json()
    assert body["progress_percentage"] == 50.0
    assert body["remaining_amount"] == 15000.0
    assert body["suggested_monthly_savings"] == 5000.0

    completed = client.put(
        f"/goals/{goal['id']}",
        json={"current_amount": 35000},
        headers=auth_headers(token),
    )
    assert completed.status_code == 200
    body = completed.json()
    assert body["status"] == "completed"
    assert body["remaining_amount"] == 0.0
    assert body["suggested_monthly_savings"] == 0.0
    assert body["progress_percentage"] == 116.7


def test_overdue_goal_reports_catch_up_amount(client):
    token = register(client)

    response = make_goal(
        client,
        token,
        name="Emergency fund",
        target=10000,
        current=1000,
        target_date=date.today() - timedelta(days=5),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "overdue"
    assert body["days_remaining"] == -5
    assert body["months_remaining"] == 0
    assert body["suggested_monthly_savings"] == 9000.0
    assert body["progress_percentage"] == 10.0


def test_list_goals_totals_and_ordering(client):
    token = register(client)
    make_goal(
        client,
        token,
        name="Later goal",
        target=10000,
        current=2000,
        target_date=date.today() + timedelta(days=120),
    )
    make_goal(
        client,
        token,
        name="Sooner goal",
        target=5000,
        current=1000,
        target_date=date.today() + timedelta(days=30),
    )

    response = client.get("/goals", headers=auth_headers(token))

    assert response.status_code == 200
    body = response.json()
    assert [item["goal_name"] for item in body["items"]] == [
        "Sooner goal",
        "Later goal",
    ]
    assert body["total_target"] == 15000.0
    assert body["total_saved"] == 3000.0
    assert body["overall_progress_percentage"] == 20.0


def test_goals_are_scoped_per_user(client):
    token = register(client, email="goal.owner@example.com", name="Owner")
    other = register(client, email="goal.other@example.com", name="Other")
    goal = make_goal(client, token).json()

    assert client.get("/goals", headers=auth_headers(other)).json()["items"] == []
    assert client.get(
        f"/goals/{goal['id']}", headers=auth_headers(other)
    ).status_code == 404
    assert client.put(
        f"/goals/{goal['id']}",
        json={"current_amount": 1},
        headers=auth_headers(other),
    ).status_code == 404
    assert client.delete(
        f"/goals/{goal['id']}", headers=auth_headers(other)
    ).status_code == 404


def test_update_and_delete_goal(client):
    token = register(client)
    goal = make_goal(client, token).json()

    updated = client.put(
        f"/goals/{goal['id']}",
        json={"goal_name": "MacBook Pro", "target_amount": 120000},
        headers=auth_headers(token),
    )
    assert updated.status_code == 200
    assert updated.json()["goal_name"] == "MacBook Pro"
    assert updated.json()["target_amount"] == 120000.0

    assert client.delete(
        f"/goals/{goal['id']}", headers=auth_headers(token)
    ).status_code == 204
    assert client.get(
        f"/goals/{goal['id']}", headers=auth_headers(token)
    ).status_code == 404


def test_goal_validation_errors(client):
    token = register(client)
    headers = auth_headers(token)
    future = (date.today() + timedelta(days=30)).isoformat()

    assert client.post(
        "/goals",
        json={
            "goal_name": "Invalid",
            "target_amount": 0,
            "target_date": future,
        },
        headers=headers,
    ).status_code == 422
    assert client.post(
        "/goals",
        json={
            "goal_name": "Invalid",
            "target_amount": 1000,
            "current_amount": -1,
            "target_date": future,
        },
        headers=headers,
    ).status_code == 422
    assert client.post(
        "/goals",
        json={
            "goal_name": "   ",
            "target_amount": 1000,
            "target_date": future,
        },
        headers=headers,
    ).status_code == 422
    assert client.post(
        "/goals",
        json={"goal_name": "No date", "target_amount": 1000},
        headers=headers,
    ).status_code == 422
