"""RF02 – POST /appointments end to end (in-memory SQLite, frozen clock at 15/01/2026 09:00)."""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from agendafacil.repositories.sqlalchemy.models import AppointmentModel


def payload(**overrides: Any) -> dict[str, Any]:
    body = {
        "customer_name": "Maria Silva",
        "customer_contact": "maria@example.com",
        "service_id": 1,
        "start_at": "2026-01-16T10:00:00-03:00",
    }
    return {**body, **overrides}


def stored_count(app: FastAPI) -> int:
    with app.state.database.session_scope() as session:
        return session.scalar(select(func.count()).select_from(AppointmentModel))


def test_creates_appointment(app: FastAPI, client: TestClient) -> None:
    response = client.post("/appointments", json=payload(service_id=4))

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "customer_name": "Maria Silva",
        "customer_contact": "maria@example.com",
        "service_id": 4,
        "start_at": "2026-01-16T10:00:00-03:00",
        "end_at": "2026-01-16T11:30:00-03:00",
        "status": "CONFIRMED",
        "created_at": "2026-01-15T09:00:00-03:00",
    }
    assert stored_count(app) == 1


def test_naive_start_is_interpreted_in_local_time(client: TestClient) -> None:
    response = client.post("/appointments", json=payload(start_at="2026-01-16T10:00:00"))

    assert response.status_code == 201
    assert response.json()["start_at"] == "2026-01-16T10:00:00-03:00"


@pytest.mark.parametrize(
    "overrides",
    [
        {"customer_name": ""},
        {"customer_name": "   "},
        {"customer_contact": ""},
        {"customer_contact": None},
    ],
)
def test_rn01_name_and_contact_are_required(
    app: FastAPI, client: TestClient, overrides: dict[str, Any]
) -> None:
    response = client.post("/appointments", json=payload(**overrides))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert stored_count(app) == 0


def test_rn02_unknown_service(app: FastAPI, client: TestClient) -> None:
    response = client.post("/appointments", json=payload(service_id=99))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SERVICE_NOT_FOUND"
    assert stored_count(app) == 0


def test_rn03_past_date(app: FastAPI, client: TestClient) -> None:
    response = client.post("/appointments", json=payload(start_at="2026-01-15T08:59:00-03:00"))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "PAST_DATE_NOT_ALLOWED"
    assert stored_count(app) == 0


def test_rn04_overlapping_slot(app: FastAPI, client: TestClient) -> None:
    manicure = client.post("/appointments", json=payload(service_id=3))  # 10:00–11:00
    assert manicure.status_code == 201

    response = client.post(
        "/appointments", json=payload(customer_name="João", start_at="2026-01-16T10:30:00-03:00")
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SLOT_UNAVAILABLE"
    assert stored_count(app) == 1


def test_rn04_adjacent_slot_is_accepted(client: TestClient) -> None:
    client.post("/appointments", json=payload())  # 10:00–10:30

    response = client.post("/appointments", json=payload(start_at="2026-01-16T10:30:00-03:00"))

    assert response.status_code == 201
