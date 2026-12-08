"""Appointment routes contract: body validation and OpenAPI exposure."""

from fastapi.testclient import TestClient

VALID_BODY = {
    "customer_name": "Maria Silva",
    "customer_contact": "maria@example.com",
    "service_id": 1,
    "start_at": "2026-01-20T10:00:00-03:00",
}


def test_create_validates_body_before_anything_else(client: TestClient) -> None:
    response = client.post("/appointments", json={**VALID_BODY, "customer_name": "  "})
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == "customer_name"


def test_openapi_exposes_every_endpoint(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert {
        "/health",
        "/appointments",
        "/appointments/{appointment_id}",
        "/appointments/{appointment_id}/cancel",
        "/appointments/availability",
    } <= set(paths)
