"""RF03 + RF04 – GET /appointments, GET /appointments/{id}, PATCH /appointments/{id}/cancel."""

from typing import Any

from fastapi.testclient import TestClient


def payload(**overrides: Any) -> dict[str, Any]:
    body = {
        "customer_name": "Maria Silva",
        "customer_contact": "maria@example.com",
        "service_id": 1,
        "start_at": "2026-01-16T10:00:00-03:00",
    }
    return {**body, **overrides}


def create(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post("/appointments", json=payload(**overrides))
    assert response.status_code == 201
    return response.json()


def test_list_empty(client: TestClient) -> None:
    response = client.get("/appointments")
    assert response.status_code == 200
    assert response.json() == []


def test_list_ordered_by_start(client: TestClient) -> None:
    late = create(client, start_at="2026-01-16T14:00:00-03:00")
    early = create(client, start_at="2026-01-16T09:00:00-03:00")

    body = client.get("/appointments").json()
    assert [a["id"] for a in body] == [early["id"], late["id"]]
    assert body[0]["start_at"] == "2026-01-16T09:00:00-03:00"


def test_get_by_id(client: TestClient) -> None:
    created = create(client)
    response = client.get(f"/appointments/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_id_is_404(client: TestClient) -> None:
    response = client.get("/appointments/999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "APPOINTMENT_NOT_FOUND"


def test_invalid_id_is_422(client: TestClient) -> None:
    assert client.get("/appointments/0").status_code == 422
    assert client.patch("/appointments/0/cancel").status_code == 422


def test_cancel(client: TestClient) -> None:
    created = create(client)
    response = client.patch(f"/appointments/{created['id']}/cancel")

    assert response.status_code == 200
    assert response.json() == {**created, "status": "CANCELLED"}
    assert client.get(f"/appointments/{created['id']}").json()["status"] == "CANCELLED"


def test_cancel_unknown_id_is_404(client: TestClient) -> None:
    response = client.patch("/appointments/999/cancel")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "APPOINTMENT_NOT_FOUND"


def test_rn05_cancel_twice_is_409(client: TestClient) -> None:
    created = create(client)
    client.patch(f"/appointments/{created['id']}/cancel")

    response = client.patch(f"/appointments/{created['id']}/cancel")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "APPOINTMENT_ALREADY_CANCELLED"


def test_rn06_cancel_frees_the_slot(client: TestClient) -> None:
    created = create(client)
    assert client.post("/appointments", json=payload()).status_code == 409

    client.patch(f"/appointments/{created['id']}/cancel")

    again = client.post("/appointments", json=payload())
    assert again.status_code == 201
    assert again.json()["status"] == "CONFIRMED"
