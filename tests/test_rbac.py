from fastapi.testclient import TestClient


def _token(client: TestClient, email: str, password: str) -> str:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_admin_can_create_record(client: TestClient) -> None:
    token = _token(client, "admin@example.com", "ChangeMe123!")
    r = client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "amount": "100.50",
            "type": "income",
            "category": "Salary",
            "occurred_on": "2026-04-01",
            "notes": "seed",
        },
    )
    assert r.status_code == 201, r.text


def test_viewer_dashboard_allowed_records_forbidden(client: TestClient) -> None:
    admin = _token(client, "admin@example.com", "ChangeMe123!")
    cr = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin}"},
        json={"email": "viewer_only@example.com", "password": "password123", "role": "viewer"},
    )
    assert cr.status_code == 201, cr.text
    vt = _token(client, "viewer_only@example.com", "password123")
    h = {"Authorization": f"Bearer {vt}"}
    assert client.get("/api/v1/dashboard/summary", headers=h).status_code == 200
    assert client.get("/api/v1/records", headers=h).status_code == 403


def test_analyst_can_read_records(client: TestClient) -> None:
    admin = _token(client, "admin@example.com", "ChangeMe123!")
    cr = client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin}"},
        json={"email": "analyst1@example.com", "password": "password123", "role": "analyst"},
    )
    assert cr.status_code == 201, cr.text
    at = _token(client, "analyst1@example.com", "password123")
    lr = client.get("/api/v1/records", headers={"Authorization": f"Bearer {at}"})
    assert lr.status_code == 200
    assert client.post(
        "/api/v1/records",
        headers={"Authorization": f"Bearer {at}"},
        json={
            "amount": "10",
            "type": "expense",
            "category": "Coffee",
            "occurred_on": "2026-04-02",
        },
    ).status_code == 403
