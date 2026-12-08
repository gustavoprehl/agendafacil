"""FI-02 – persistence failure while cancelling an appointment (Desafio 2, issue #18).

The appointment is created *before* the fault is injected; then ``PATCH /appointments/{id}/cancel``
runs with the fault active. Variants, each hitting a different layer:

a. ``dependency_overrides``: the repository's ``update_status`` raises ``PersistenceError``;
b. ``mock.patch`` on ``Session.flush``: the driver raises ``OperationalError``, which must be
   translated by ``translate_db_errors``;
c. "partial write": the real ``update_status`` flushes ``CANCELLED`` and *then* the failure happens,
   so the unit of work must roll the flushed change back (RN07);
d. the transaction ``commit`` itself fails, reaching the ``except SQLAlchemyError`` branch of
   ``Database.session_scope`` (this variant caught a regression where that branch committed
   instead of rolling back);
e. the failure is logged with the request id.

In every case the API must answer 503 ``PERSISTENCE_ERROR`` in the standard format without
leaking a stack trace, the appointment must stay ``CONFIRMED``, the slot must stay taken (RN04)
and, once the fault is removed, the cancellation must work.
"""

import logging
from collections.abc import Iterator
from typing import Any
from unittest import mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from agendafacil.api.dependencies import SessionDep, get_appointment_repository
from agendafacil.core.logging import REQUEST_ID_HEADER, RequestIdFilter
from agendafacil.domain.entities import Appointment
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.domain.exceptions import PersistenceError
from agendafacil.repositories.sqlalchemy.appointment_repository import (
    SqlAlchemyAppointmentRepository,
)

pytestmark = pytest.mark.fault

BODY = {
    "customer_name": "Maria Silva",
    "customer_contact": "maria@example.com",
    "service_id": 1,
    "start_at": "2026-01-16T10:00:00-03:00",
}


def create_appointment(client: TestClient) -> int:
    response = client.post("/appointments", json=BODY)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def cancel(client: TestClient, appointment_id: int, **kwargs: Any) -> Any:
    return client.patch(f"/appointments/{appointment_id}/cancel", **kwargs)


def assert_persistence_error(response: Any) -> None:
    assert response.status_code == 503, response.text
    body = response.json()
    assert body["error"]["code"] == "PERSISTENCE_ERROR"
    assert set(body["error"]) >= {"code", "message"}
    text = response.text
    assert "Traceback" not in text
    assert "OperationalError" not in text
    assert "sqlite" not in text.lower()


def assert_still_confirmed_and_slot_taken(client: TestClient, appointment_id: int) -> None:
    stored = client.get(f"/appointments/{appointment_id}")
    assert stored.status_code == 200
    assert stored.json()["status"] == AppointmentStatus.CONFIRMED.value  # nothing half-written

    retry = client.post("/appointments", json={**BODY, "customer_name": "João Souza"})
    assert retry.status_code == 409  # RN04: the slot is still occupied
    assert retry.json()["error"]["code"] == "SLOT_UNAVAILABLE"


def assert_recovers(client: TestClient, appointment_id: int) -> None:
    response = cancel(client, appointment_id)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == AppointmentStatus.CANCELLED.value

    rebook = client.post("/appointments", json={**BODY, "customer_name": "João Souza"})
    assert rebook.status_code == 201  # RN06: cancelling frees the slot


# ------------------------------------------------------------------ fault variants
class FailingUpdateRepository(SqlAlchemyAppointmentRepository):
    """Real repository whose ``update_status`` always fails (variant a); ``add`` still works."""

    def update_status(self, appointment_id: int, status: AppointmentStatus) -> Appointment:
        raise PersistenceError()


@pytest.fixture
def failing_update_repository(app: FastAPI) -> Iterator[None]:
    # Keeps the real session dependency, so the transaction behaves as in production.
    def factory(session: SessionDep) -> SqlAlchemyAppointmentRepository:
        return FailingUpdateRepository(session)

    app.dependency_overrides[get_appointment_repository] = factory
    yield
    app.dependency_overrides.clear()


def test_fi02_repository_update_status_raises(
    app: FastAPI, client: TestClient, failing_update_repository: None
) -> None:
    appointment_id = create_appointment(client)

    response = cancel(client, appointment_id)

    assert_persistence_error(response)
    assert_still_confirmed_and_slot_taken(client, appointment_id)

    app.dependency_overrides.clear()  # fault removed: the system recovers
    assert_recovers(client, appointment_id)


def test_fi02_driver_error_on_flush_is_translated(client: TestClient) -> None:
    appointment_id = create_appointment(client)
    driver_error = OperationalError("UPDATE appointments", {}, Exception("disk I/O error"))

    with mock.patch.object(Session, "flush", side_effect=driver_error):
        response = cancel(client, appointment_id)

    assert_persistence_error(response)
    assert_still_confirmed_and_slot_taken(client, appointment_id)
    assert_recovers(client, appointment_id)


def test_fi02_failure_after_flush_is_rolled_back(client: TestClient) -> None:
    appointment_id = create_appointment(client)
    real_update = SqlAlchemyAppointmentRepository.update_status

    def update_then_fail(self: SqlAlchemyAppointmentRepository, *args: Any) -> Any:
        real_update(self, *args)  # CANCELLED is flushed inside the open transaction
        raise PersistenceError()

    with mock.patch.object(SqlAlchemyAppointmentRepository, "update_status", update_then_fail):
        response = cancel(client, appointment_id)

    assert_persistence_error(response)
    assert_still_confirmed_and_slot_taken(client, appointment_id)  # RN07: rolled back
    assert_recovers(client, appointment_id)


def test_fi02_commit_failure_is_rolled_back(client: TestClient) -> None:
    appointment_id = create_appointment(client)
    real_commit = Session.commit
    calls = {"n": 0}

    def commit_fails_once(self: Session) -> None:
        calls["n"] += 1
        if calls["n"] == 1:  # the request's own commit fails; later calls behave normally
            raise OperationalError("COMMIT", {}, Exception("database is locked"))
        real_commit(self)

    with mock.patch.object(Session, "commit", commit_fails_once):
        response = cancel(client, appointment_id)

    assert_persistence_error(response)
    # session_scope must roll back on a SQLAlchemyError; committing here would persist CANCELLED.
    assert_still_confirmed_and_slot_taken(client, appointment_id)
    assert_recovers(client, appointment_id)


def test_fi02_failure_is_logged_with_request_id(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    appointment_id = create_appointment(client)
    # The app logger does not propagate to root, so attach caplog's handler to it directly.
    app_logger = logging.getLogger("agendafacil")
    caplog.handler.addFilter(RequestIdFilter())
    app_logger.addHandler(caplog.handler)
    driver_error = OperationalError("UPDATE", {}, Exception("disk I/O error"))
    try:
        with mock.patch.object(Session, "flush", side_effect=driver_error):
            response = cancel(client, appointment_id, headers={REQUEST_ID_HEADER: "fi-02-test"})
    finally:
        app_logger.removeHandler(caplog.handler)

    assert response.status_code == 503
    assert response.headers[REQUEST_ID_HEADER] == "fi-02-test"
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors, "infrastructure failure must be logged"
    assert "PERSISTENCE_ERROR" in errors[0].getMessage()
    assert errors[0].request_id == "fi-02-test"  # type: ignore[attr-defined]
    assert errors[0].exc_info is not None  # stack trace stays in the log, not in the response
