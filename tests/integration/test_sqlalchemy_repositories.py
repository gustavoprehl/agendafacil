from collections.abc import Iterator
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import OperationalError

from agendafacil.core.database import Database
from agendafacil.domain.entities import Appointment, Service
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.domain.exceptions import PersistenceError
from agendafacil.repositories.sqlalchemy.appointment_repository import (
    SqlAlchemyAppointmentRepository,
)
from agendafacil.repositories.sqlalchemy.models import UTCDateTime
from agendafacil.repositories.sqlalchemy.service_repository import SqlAlchemyServiceRepository
from tests.conftest import FIXED_NOW

SERVICE = Service(name="Barba", description="d", price=Decimal("30.00"), duration_minutes=30)


@pytest.fixture
def database() -> Iterator[Database]:
    db = Database("sqlite:///:memory:")
    db.create_schema()
    yield db
    db.dispose()


def test_add_and_read_back(database: Database) -> None:
    with database.session_scope() as session:
        created = SqlAlchemyServiceRepository(session).add(SERVICE)

    with database.session_scope() as session:
        repo = SqlAlchemyServiceRepository(session)
        assert repo.get_by_id(created.id or 0) == created
        assert repo.list_all() == [created]
        assert repo.get_by_id(999) is None
    assert created.price == Decimal("30.00")


def test_session_scope_rolls_back_on_error(database: Database) -> None:
    with pytest.raises(RuntimeError), database.session_scope() as session:
        SqlAlchemyServiceRepository(session).add(SERVICE)
        raise RuntimeError("boom")

    with database.session_scope() as session:
        assert SqlAlchemyServiceRepository(session).list_all() == []


def test_database_errors_become_persistence_error(database: Database) -> None:
    database.drop_schema()  # every query now fails with "no such table"

    with pytest.raises(PersistenceError) as exc_info, database.session_scope() as session:
        SqlAlchemyServiceRepository(session).list_all()

    assert isinstance(exc_info.value.__cause__, OperationalError)


def test_utc_datetime_round_trip_and_naive_rejection() -> None:
    column = UTCDateTime()
    stored = column.process_bind_param(FIXED_NOW, None)  # type: ignore[arg-type]
    assert stored is not None and stored.tzinfo is None
    restored = column.process_result_value(stored, None)  # type: ignore[arg-type]
    assert restored == FIXED_NOW
    assert column.process_bind_param(None, None) is None  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Naive"):
        column.process_bind_param(datetime(2026, 1, 1), None)  # type: ignore[arg-type]


def test_appointment_repository_add_and_overlap(database: Database) -> None:
    start = FIXED_NOW + timedelta(days=1)
    with database.session_scope() as session:
        service = SqlAlchemyServiceRepository(session).add(SERVICE)
        repo = SqlAlchemyAppointmentRepository(session)
        created = repo.add(
            Appointment(
                customer_name="Ana",
                customer_contact="ana@example.com",
                service_id=service.id or 0,
                start_at=start,
                end_at=start + timedelta(minutes=30),
                created_at=FIXED_NOW,
            )
        )

    assert created.id == 1
    assert created.status is AppointmentStatus.CONFIRMED
    assert created.start_at == start  # same instant, returned in UTC
    assert created.created_at == FIXED_NOW

    with database.session_scope() as session:
        repo = SqlAlchemyAppointmentRepository(session)
        assert repo.has_active_overlap(start + timedelta(minutes=29), start + timedelta(hours=1))
        assert repo.has_active_overlap(start - timedelta(minutes=10), start + timedelta(minutes=1))
        assert not repo.has_active_overlap(
            start + timedelta(minutes=30), start + timedelta(hours=1)
        )
        assert not repo.has_active_overlap(start - timedelta(minutes=30), start)


def test_appointment_repository_list_active_between(database: Database) -> None:
    day = FIXED_NOW + timedelta(days=1)

    def appointment(offset_min: int, minutes: int, status: AppointmentStatus) -> Appointment:
        start = day + timedelta(minutes=offset_min)
        return Appointment(
            customer_name="Ana",
            customer_contact="ana@example.com",
            service_id=1,
            start_at=start,
            end_at=start + timedelta(minutes=minutes),
            status=status,
        )

    with database.session_scope() as session:
        SqlAlchemyServiceRepository(session).add(SERVICE)
        repo = SqlAlchemyAppointmentRepository(session)
        late = repo.add(appointment(120, 30, AppointmentStatus.CONFIRMED))
        early = repo.add(appointment(0, 60, AppointmentStatus.CONFIRMED))
        repo.add(appointment(60, 30, AppointmentStatus.CANCELLED))
        repo.add(appointment(-60, 60, AppointmentStatus.CONFIRMED))

    with database.session_scope() as session:
        repo = SqlAlchemyAppointmentRepository(session)
        window = repo.list_active_between(day, day + timedelta(hours=3))
        assert [a.id for a in window] == [early.id, late.id]
        assert window[0].start_at == day
        assert repo.list_active_between(day + timedelta(minutes=60), day + timedelta(hours=2)) == []


def test_appointment_repository_get_list_and_update_status(database: Database) -> None:
    day = FIXED_NOW + timedelta(days=1)

    def appointment(offset_min: int) -> Appointment:
        start = day + timedelta(minutes=offset_min)
        return Appointment(
            customer_name="Ana",
            customer_contact="ana@example.com",
            service_id=1,
            start_at=start,
            end_at=start + timedelta(minutes=30),
            status=AppointmentStatus.CONFIRMED,
        )

    with database.session_scope() as session:
        SqlAlchemyServiceRepository(session).add(SERVICE)
        repo = SqlAlchemyAppointmentRepository(session)
        late = repo.add(appointment(120))
        early = repo.add(appointment(0))

    with database.session_scope() as session:
        repo = SqlAlchemyAppointmentRepository(session)
        assert [a.id for a in repo.list_all()] == [early.id, late.id]
        assert repo.get_by_id(late.id) == late
        assert repo.get_by_id(999) is None
        cancelled = repo.update_status(early.id, AppointmentStatus.CANCELLED)
        assert cancelled.status is AppointmentStatus.CANCELLED

    with database.session_scope() as session:
        stored = SqlAlchemyAppointmentRepository(session).get_by_id(early.id)
        assert stored is not None and stored.status is AppointmentStatus.CANCELLED
