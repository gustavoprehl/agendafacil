"""Appointment routes are registered with their final contract but still return 501.

These tests will be replaced by real behaviour tests in issues #6, #7 and #8.
"""

import pytest
from fastapi.testclient import TestClient

VALID_BODY = {
    "customer_name": "Maria Silva",
    "customer_contact": "maria@example.com",
    "service_id": 1,
    "start_at": "2026-01-20T10:00:00-03:00",
}


@pytest.mark.parametrize(
    ("method", "url", "kwargs"),
    [
        ("POST", "/appointments", {"json": VALID_BODY}),
        ("GET", "/appointments", {}),
        ("GET", "/appointments/1", {}),
        ("PATCH", "/appointments/1/cancel", {}),
        ("GET", "/appointments/availability", {"params": {"service_id": 1, "date": "2026-01-20"}}),
    ],
)
def test_route_is_registered_and_not_implemented(
    client: TestClient, method: str, url: str, kwargs: dict[str, object]
) -> None:
    response = client.request(method, url, **kwargs)  # type: ignore[arg-type]
    assert response.status_code == 501
    assert response.json()["error"]["code"] == "NOT_IMPLEMENTED"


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
