"""RF02 – AppointmentService.create with fake repositories and a frozen clock."""

from datetime import UTC, datetime, timedelta

import pytest

from agendafacil.core.clock import FixedClock
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.domain.exceptions import PastDateNotAllowed, ServiceNotFound, SlotUnavailable
from agendafacil.seed import DEFAULT_SERVICES
from agendafacil.services.appointment_service import AppointmentService
from tests.conftest import FIXED_NOW, TZ
from tests.unit.fakes import FakeAppointmentRepository, FakeServiceRepository

HAIRCUT, BEARD, MANICURE, MASSAGE = 1, 2, 3, 4  # 30, 30, 60 and 90 minutes
TOMORROW_10H = datetime(2026, 1, 16, 10, 0, tzinfo=TZ)


@pytest.fixture
def appointments() -> FakeAppointmentRepository:
    return FakeAppointmentRepository()


@pytest.fixture
def service(appointments: FakeAppointmentRepository) -> AppointmentService:
    return AppointmentService(
        appointments, FakeServiceRepository(list(DEFAULT_SERVICES)), FixedClock(FIXED_NOW)
    )


def book(service: AppointmentService, start: datetime, service_id: int = HAIRCUT):
    return service.create("Maria Silva", "maria@example.com", service_id, start)


class TestSuccess:
    def test_creates_confirmed_appointment_with_end_from_duration(
        self, service: AppointmentService
    ) -> None:
        created = book(service, TOMORROW_10H, MASSAGE)

        assert created.id == 1
        assert created.status is AppointmentStatus.CONFIRMED
        assert created.start_at == TOMORROW_10H
        assert created.end_at == TOMORROW_10H + timedelta(minutes=90)
        assert created.created_at == FIXED_NOW
        assert (created.customer_name, created.customer_contact) == (
            "Maria Silva",
            "maria@example.com",
        )

    def test_naive_datetime_is_read_in_local_timezone(self, service: AppointmentService) -> None:
        created = book(service, TOMORROW_10H.replace(tzinfo=None))

        assert created.start_at == TOMORROW_10H
        assert created.start_at.utcoffset() == timedelta(hours=-3)

    def test_other_timezone_is_converted_to_local(self, service: AppointmentService) -> None:
        created = book(service, datetime(2026, 1, 16, 13, 0, tzinfo=UTC))

        assert created.start_at == TOMORROW_10H
        assert created.start_at.tzinfo == TZ

    def test_starting_exactly_now_is_allowed(self, service: AppointmentService) -> None:
        assert book(service, FIXED_NOW).status is AppointmentStatus.CONFIRMED


class TestRules:
    def test_rn02_unknown_service(
        self, service: AppointmentService, appointments: FakeAppointmentRepository
    ) -> None:
        with pytest.raises(ServiceNotFound):
            book(service, TOMORROW_10H, service_id=99)
        assert appointments.list_all() == []

    def test_rn03_past_date(
        self, service: AppointmentService, appointments: FakeAppointmentRepository
    ) -> None:
        with pytest.raises(PastDateNotAllowed):
            book(service, FIXED_NOW - timedelta(minutes=1))
        assert appointments.list_all() == []


class TestConflictRN04:
    """Existing booking: massage 10:00–11:30."""

    @pytest.fixture(autouse=True)
    def existing(self, service: AppointmentService) -> None:
        book(service, TOMORROW_10H, MASSAGE)

    @pytest.mark.parametrize(
        ("start_offset_min", "service_id", "case"),
        [
            (0, HAIRCUT, "same start"),
            (-15, HAIRCUT, "partial overlap at the beginning"),
            (75, MANICURE, "partial overlap at the end"),
            (30, HAIRCUT, "contained"),
            (-30, MASSAGE, "contains the existing one"),
        ],
    )
    def test_overlapping_interval_is_rejected(
        self,
        service: AppointmentService,
        appointments: FakeAppointmentRepository,
        start_offset_min: int,
        service_id: int,
        case: str,
    ) -> None:
        with pytest.raises(SlotUnavailable):
            book(service, TOMORROW_10H + timedelta(minutes=start_offset_min), service_id)
        assert len(appointments.list_all()) == 1, case

    @pytest.mark.parametrize(
        ("start_offset_min", "service_id"),
        [(-30, HAIRCUT), (90, HAIRCUT)],  # 09:30–10:00 and 11:30–12:00 only touch the edges
    )
    def test_adjacent_interval_is_accepted(
        self, service: AppointmentService, start_offset_min: int, service_id: int
    ) -> None:
        created = book(service, TOMORROW_10H + timedelta(minutes=start_offset_min), service_id)
        assert created.status is AppointmentStatus.CONFIRMED

    def test_conflict_applies_across_services(self, service: AppointmentService) -> None:
        with pytest.raises(SlotUnavailable):
            book(service, TOMORROW_10H + timedelta(minutes=30), BEARD)

    def test_cancelled_appointment_does_not_block(
        self, service: AppointmentService, appointments: FakeAppointmentRepository
    ) -> None:
        appointments.update_status(1, AppointmentStatus.CANCELLED)

        assert book(service, TOMORROW_10H).status is AppointmentStatus.CONFIRMED
