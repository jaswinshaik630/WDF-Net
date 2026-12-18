import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_and_login(client):
    email = f"test-{uuid4()}@example.com"
    response = client.post("/api/auth/register", json={
        "name": "Test User",
        "email": email,
        "password": "StrongPass123",
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

    login = client.post("/api/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login.status_code == 200


def test_missing_dataset_responses_are_explicit(client):
    response = client.post("/api/auth/register", json={
        "name": "Missing Dataset Test",
        "email": f"missing-dataset-{uuid4()}@example.com",
        "password": "StrongPass123",
    })
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    dashboard = client.get("/api/analytics/dashboard", params={"dataset_id": "missing"}, headers=headers)
    employee = client.get("/api/analytics/employee", params={"dataset_id": "missing"}, headers=headers)
    training = client.post("/api/models/train", params={"dataset_id": "missing"}, headers=headers)
    forecast = client.post(
        "/api/forecast",
        params={"dataset_id": "missing"},
        headers=headers,
        json={"department": "Engineering", "months": 3},
    )
    report = client.get("/api/reports/csv", params={"dataset_id": "missing"}, headers=headers)

    assert dashboard.status_code == 404
    assert employee.status_code == 404
    assert training.status_code == 404
    assert forecast.status_code == 404
    assert report.status_code == 404
    assert dashboard.json()["detail"] == "Dataset not found for this account."
