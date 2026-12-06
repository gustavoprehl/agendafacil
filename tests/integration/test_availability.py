"""RF05 – GET /appointments/availability end to end (in-memory SQLite, frozen clock)."""

from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agendafacil.domain.entities import Appointment
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.repositories.sqlalchemy.appointment_repository import (
    SqlAlchemyAppointmentRepository,
)
from tests.conftest import TZ

URL = "/appointments/availability"
TOMORROW = "2026-01-16"


def availability(client: TestClient, service_id: int = 1, day: str = TOMORROW) -> Any:
    return client.get(URL, params={"service_id": service_id, "date": day})


def starts(response: Any) -> list[str]:
    return [slot["start_at"][11:16] for slot in response.json()["slots"]]


def book(client: TestClient, start_at: str, service_id: int = 1) -> None:
    response = client.post(
        "/appointments",
        json={
            "customer_name": "Maria Silva",
            "customer_contact": "maria@example.com",
            "service_id": service_id,
            "start_at": start_at,
        },
    )
    assert response.status_code == 201, response.text


def test_free_day_returns_every_slot(client: TestClient) -> None:
    response = availability(client)

    assert response.status_code == 200
    body = response.json()
    assert body["service_id"] == 1
    assert body["date"] == TOMORROW
    assert len(body["slots"]) == 20
    assert body["slots"][0] == {
        "start_at": "2026-01-16T08:00:00-03:00",
        "end_at": "2026-01-16T08:30:00-03:00",
    }
    assert body["slots"][-1]["end_at"] == "2026-01-16T18:00:00-03:00"


def test_long_service_must_end_by_closing_time(client: TestClient) -> None:
    offered = starts(availability(client, service_id=4))

    assert offered[-1] == "16:30"
    assert "17:00" not in offered


def test_today_hides_past_slots(client: TestClient) -> None:
    assert starts(availability(client, day="2026-01-15"))[0] == "09:00"


def test_past_day_returns_no_slots(client: TestClient) -> None:
    response = availability(client, day="2026-01-14")

    assert response.status_code == 200
    assert response.json()["slots"] == []


def test_rn04_booked_interval_disappears(client: TestClient) -> None:
    book(client, "2026-01-16T10:00:00-03:00", service_id=3)

    offered = starts(availability(client))

    assert {"10:00", "10:30"}.isdisjoint(offered)
    assert {"09:30", "11:00"} <= set(offered)


def test_rn04_offered_slot_can_be_booked_and_then_disappears(client: TestClient) -> None:
    first = availability(client, service_id=4).json()["slots"][0]

    book(client, first["start_at"], service_id=4)

    assert first["start_at"][11:16] not in starts(availability(client, service_id=4))


def test_rn06_cancelled_appointment_does_not_block(app: FastAPI, client: TestClient) -> None:
    start = datetime(2026, 1, 16, 10, 0, tzinfo=TZ)
    with app.state.database.session_scope() as session:
        SqlAlchemyAppointmentRepository(session).add(
            Appointment(
                customer_name="Ana",
                customer_contact="ana@example.com",
                service_id=1,
                start_at=start,
                end_at=start + timedelta(minutes=30),
                status=AppointmentStatus.CANCELLED,
            )
        )

    assert "10:00" in starts(availability(client))


def test_rn02_unknown_service(client: TestClient) -> None:
    response = availability(client, service_id=99)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SERVICE_NOT_FOUND"


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"service_id": 1}, "date"),
        ({"date": TOMORROW}, "service_id"),
        ({"service_id": 1, "date": "16/01/2026"}, "date"),
        ({"service_id": 0, "date": TOMORROW}, "service_id"),
        ({"service_id": "abc", "date": TOMORROW}, "service_id"),
    ],
)
def test_invalid_query_parameters(client: TestClient, params: dict[str, Any], field: str) -> None:
    response = client.get(URL, params=params)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0]["field"] == f"query.{field}"
