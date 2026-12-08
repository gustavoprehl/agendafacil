"""FI-01 – persistence failure while creating an appointment (Desafio 2, issue #17).

The fault is injected at the repository boundary while ``POST /appointments`` runs, in three
variants that hit different layers:

1. ``dependency_overrides``: the repository's ``add`` raises ``PersistenceError`` directly;
2. ``mock.patch`` on ``Session.flush``: the database driver raises ``OperationalError``, which
   must be translated by ``translate_db_errors``;
3. "partial write": the real ``add`` runs (the row is flushed) and *then* the failure happens,
   proving that the unit of work rolls the flushed row back (RN07).

In every case the API must answer 503 ``PERSISTENCE_ERROR`` in the standard format without
leaking a stack trace, nothing may be stored and the slot must remain bookable.
"""

import logging
from collections.abc import Iterator
from typing import Any
from unittest import mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from agendafacil.api.dependencies import SessionDep, get_appointment_repository
from agendafacil.core.logging import REQUEST_ID_HEADER, RequestIdFilter
from agendafacil.domain.entities import Appointment
from agendafacil.domain.exceptions import PersistenceError
from agendafacil.repositories.sqlalchemy.appointment_repository import (
    SqlAlchemyAppointmentRepository,
)
from agendafacil.repositories.sqlalchemy.models import AppointmentModel

pytestmark = pytest.mark.fault

BODY = {
    "customer_name": "Maria Silva",
    "customer_contact": "maria@example.com",
    "service_id": 1,
    "start_at": "2026-01-16T10:00:00-03:00",
}


def stored_count(app: FastAPI) -> int:
    with app.state.database.session_scope() as session:
        return session.scalar(select(func.count()).select_from(AppointmentModel))


def assert_persistence_error(response: Any) -> None:
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "PERSISTENCE_ERROR"
    assert set(body["error"]) >= {"code", "message"}
    text = response.text
    assert "Traceback" not in text
    assert "OperationalError" not in text
    assert "sqlite" not in text.lower()


def assert_slot_still_free(client: TestClient) -> None:
    retry = client.post("/appointments", json=BODY)
    assert retry.status_code == 201
    assert retry.json()["status"] == "CONFIRMED"


# ------------------------------------------------------------------ fault variants
class FailingAppointmentRepository(SqlAlchemyAppointmentRepository):
    """Real repository whose ``add`` always fails (variant 1)."""

    def add(self, appointment: Appointment) -> Appointment:
        raise PersistenceError()


@pytest.fixture
def failing_repository(app: FastAPI) -> Iterator[None]:
    # Keeps the real session dependency, so the transaction behaves as in production.
    def factory(session: SessionDep) -> SqlAlchemyAppointmentRepository:
        return FailingAppointmentRepository(session)

    app.dependency_overrides[get_appointment_repository] = factory
    yield
    app.dependency_overrides.clear()


def test_fi01_repository_add_raises(
    app: FastAPI, client: TestClient, failing_repository: None
) -> None:
    response = client.post("/appointments", json=BODY)

    assert_persistence_error(response)
    assert stored_count(app) == 0

    app.dependency_overrides.clear()  # fault removed: the system recovers
    assert_slot_still_free(client)


def test_fi01_driver_error_on_flush_is_translated(app: FastAPI, client: TestClient) -> None:
    driver_error = OperationalError("INSERT INTO appointments", {}, Exception("disk I/O error"))

    with mock.patch.object(Session, "flush", side_effect=driver_error):
        response = client.post("/appointments", json=BODY)

    assert_persistence_error(response)
    assert stored_count(app) == 0
    assert_slot_still_free(client)


def test_fi01_failure_after_flush_is_rolled_back(app: FastAPI, client: TestClient) -> None:
    real_add = SqlAlchemyAppointmentRepository.add

    def add_then_fail(self: SqlAlchemyAppointmentRepository, appointment: Appointment) -> Any:
        real_add(self, appointment)  # the row is flushed inside the open transaction
        raise PersistenceError()

    with mock.patch.object(SqlAlchemyAppointmentRepository, "add", add_then_fail):
        response = client.post("/appointments", json=BODY)

    assert_persistence_error(response)
    assert stored_count(app) == 0  # RN07: the flushed row was rolled back
    assert_slot_still_free(client)


def test_fi01_failure_is_logged_with_request_id(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    # The app logger does not propagate to root, so attach caplog's handler to it directly.
    app_logger = logging.getLogger("agendafacil")
    caplog.handler.addFilter(RequestIdFilter())
    app_logger.addHandler(caplog.handler)
    driver_error = OperationalError("INSERT", {}, Exception("disk I/O error"))
    try:
        with mock.patch.object(Session, "flush", side_effect=driver_error):
            response = client.post(
                "/appointments", json=BODY, headers={REQUEST_ID_HEADER: "fi-01-test"}
            )
    finally:
        app_logger.removeHandler(caplog.handler)

    assert response.status_code == 503
    assert response.headers[REQUEST_ID_HEADER] == "fi-01-test"
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors, "infrastructure failure must be logged"
    assert "PERSISTENCE_ERROR" in errors[0].getMessage()
    assert errors[0].request_id == "fi-01-test"  # type: ignore[attr-defined]
    assert errors[0].exc_info is not None  # stack trace stays in the log, not in the response
