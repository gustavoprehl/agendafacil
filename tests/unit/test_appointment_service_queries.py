"""RF03 (list/get) and RF04 (cancel, RN05/RN06) – AppointmentService with fakes."""

from datetime import datetime, timedelta

import pytest

from agendafacil.core.clock import FixedClock
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.domain.exceptions import (
    AppointmentAlreadyCancelled,
    AppointmentNotFound,
    SlotUnavailable,
)
from agendafacil.seed import DEFAULT_SERVICES
from agendafacil.services.appointment_service import AppointmentService
from tests.conftest import FIXED_NOW, TZ
from tests.unit.fakes import FakeAppointmentRepository, FakeServiceRepository

TOMORROW_10H = datetime(2026, 1, 16, 10, 0, tzinfo=TZ)


@pytest.fixture
def service() -> AppointmentService:
    return AppointmentService(
        FakeAppointmentRepository(),
        FakeServiceRepository(list(DEFAULT_SERVICES)),
        FixedClock(FIXED_NOW),
    )


def book(service: AppointmentService, start: datetime = TOMORROW_10H):
    return service.create("Maria Silva", "maria@example.com", 1, start)


class TestListAndGet:
    def test_list_is_empty_without_appointments(self, service: AppointmentService) -> None:
        assert service.list_appointments() == []

    def test_list_is_ordered_by_start(self, service: AppointmentService) -> None:
        late = book(service, TOMORROW_10H + timedelta(hours=2))
        early = book(service, TOMORROW_10H)
        assert [a.id for a in service.list_appointments()] == [early.id, late.id]

    def test_get_by_id(self, service: AppointmentService) -> None:
        created = book(service)
        assert service.get(created.id) == created  # type: ignore[arg-type]

    def test_get_unknown_id(self, service: AppointmentService) -> None:
        with pytest.raises(AppointmentNotFound):
            service.get(99)


class TestCancel:
    def test_cancel_sets_cancelled(self, service: AppointmentService) -> None:
        created = book(service)
        cancelled = service.cancel(created.id)  # type: ignore[arg-type]
        assert cancelled.status is AppointmentStatus.CANCELLED
        assert service.get(created.id).status is AppointmentStatus.CANCELLED  # type: ignore[arg-type]

    def test_rn05_unknown_id(self, service: AppointmentService) -> None:
        with pytest.raises(AppointmentNotFound):
            service.cancel(99)

    def test_rn05_already_cancelled(self, service: AppointmentService) -> None:
        created = book(service)
        service.cancel(created.id)  # type: ignore[arg-type]
        with pytest.raises(AppointmentAlreadyCancelled):
            service.cancel(created.id)  # type: ignore[arg-type]

    def test_rn06_cancel_frees_the_slot(self, service: AppointmentService) -> None:
        created = book(service)
        with pytest.raises(SlotUnavailable):
            book(service)
        service.cancel(created.id)  # type: ignore[arg-type]
        assert book(service).status is AppointmentStatus.CONFIRMED
