"""RF05 – AvailabilityService.available_slots with fake repositories and a frozen clock."""

from datetime import date, datetime, time, timedelta

import pytest

from agendafacil.core.clock import FixedClock
from agendafacil.domain.entities import Appointment, TimeSlot
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.domain.exceptions import ServiceNotFound
from agendafacil.seed import DEFAULT_SERVICES
from agendafacil.services.appointment_service import AppointmentService
from agendafacil.services.availability_service import AvailabilityService
from tests.conftest import FIXED_NOW, TZ
from tests.unit.fakes import FakeAppointmentRepository, FakeServiceRepository

HAIRCUT, BEARD, MANICURE, MASSAGE = 1, 2, 3, 4  # 30, 30, 60 and 90 minutes
TODAY = FIXED_NOW.date()
TOMORROW = TODAY + timedelta(days=1)


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=TZ)


def starts(slots: list[TimeSlot]) -> list[str]:
    return [slot.start_at.strftime("%H:%M") for slot in slots]


@pytest.fixture
def appointments() -> FakeAppointmentRepository:
    return FakeAppointmentRepository()


@pytest.fixture
def services() -> FakeServiceRepository:
    return FakeServiceRepository(list(DEFAULT_SERVICES))


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(FIXED_NOW)


@pytest.fixture
def availability(
    appointments: FakeAppointmentRepository, services: FakeServiceRepository, clock: FixedClock
) -> AvailabilityService:
    return AvailabilityService(
        appointments,
        services,
        clock,
        business_open=time(8, 0),
        business_close=time(18, 0),
        slot_minutes=30,
    )


def book(
    appointments: FakeAppointmentRepository,
    start: datetime,
    minutes: int,
    status: AppointmentStatus = AppointmentStatus.CONFIRMED,
) -> Appointment:
    return appointments.add(
        Appointment(
            customer_name="Ana",
            customer_contact="ana@example.com",
            service_id=HAIRCUT,
            start_at=start,
            end_at=start + timedelta(minutes=minutes),
            status=status,
        )
    )


class TestBusinessHours:
    def test_free_day_offers_every_slot_inside_business_hours(
        self, availability: AvailabilityService
    ) -> None:
        slots = availability.available_slots(HAIRCUT, TOMORROW)

        assert len(slots) == 20
        assert slots[0] == TimeSlot(at(TOMORROW, 8), at(TOMORROW, 8, 30))
        assert slots[-1] == TimeSlot(at(TOMORROW, 17, 30), at(TOMORROW, 18))

    @pytest.mark.parametrize(
        ("service_id", "minutes", "last_start"),
        [(HAIRCUT, 30, "17:30"), (MANICURE, 60, "17:00"), (MASSAGE, 90, "16:30")],
    )
    def test_slot_must_end_by_closing_time(
        self, availability: AvailabilityService, service_id: int, minutes: int, last_start: str
    ) -> None:
        slots = availability.available_slots(service_id, TOMORROW)

        assert starts(slots)[-1] == last_start
        assert all(slot.end_at - slot.start_at == timedelta(minutes=minutes) for slot in slots)
        assert all(slot.end_at <= at(TOMORROW, 18) for slot in slots)

    def test_slots_are_returned_in_local_timezone(self, availability: AvailabilityService) -> None:
        slot = availability.available_slots(HAIRCUT, TOMORROW)[0]
        assert slot.start_at.utcoffset() == timedelta(hours=-3)

    def test_business_hours_and_slot_size_are_configurable(
        self,
        appointments: FakeAppointmentRepository,
        services: FakeServiceRepository,
        clock: FixedClock,
    ) -> None:
        availability = AvailabilityService(
            appointments,
            services,
            clock,
            business_open=time(9, 0),
            business_close=time(12, 0),
            slot_minutes=60,
        )

        assert starts(availability.available_slots(HAIRCUT, TOMORROW)) == [
            "09:00",
            "10:00",
            "11:00",
        ]


class TestPast:
    def test_today_hides_slots_that_already_started(
        self, availability: AvailabilityService
    ) -> None:
        assert starts(availability.available_slots(HAIRCUT, TODAY))[:2] == ["09:00", "09:30"]

    def test_slot_in_progress_is_hidden(
        self, availability: AvailabilityService, clock: FixedClock
    ) -> None:
        clock.set(at(TODAY, 9, 1))
        assert starts(availability.available_slots(HAIRCUT, TODAY))[0] == "09:30"

    def test_past_day_has_no_slots(self, availability: AvailabilityService) -> None:
        assert availability.available_slots(HAIRCUT, TODAY - timedelta(days=1)) == []

    def test_after_closing_today_has_no_slots(
        self, availability: AvailabilityService, clock: FixedClock
    ) -> None:
        clock.set(at(TODAY, 18))
        assert availability.available_slots(HAIRCUT, TODAY) == []


class TestConflictRN04:
    """Existing booking tomorrow: massage 10:00–11:30."""

    @pytest.fixture(autouse=True)
    def existing(self, appointments: FakeAppointmentRepository) -> Appointment:
        return book(appointments, at(TOMORROW, 10), 90)

    def test_occupied_interval_is_not_offered(self, availability: AvailabilityService) -> None:
        offered = starts(availability.available_slots(HAIRCUT, TOMORROW))

        assert {"10:00", "10:30", "11:00"}.isdisjoint(offered)
        assert len(offered) == 20 - 3

    def test_adjacent_slots_are_offered(self, availability: AvailabilityService) -> None:
        offered = starts(availability.available_slots(HAIRCUT, TOMORROW))
        assert {"09:30", "11:30"} <= set(offered)

    def test_longer_service_cannot_partially_overlap(
        self, availability: AvailabilityService
    ) -> None:
        offered = starts(availability.available_slots(MANICURE, TOMORROW))

        assert "09:30" not in offered
        assert {"09:00", "11:30"} <= set(offered)

    def test_conflict_applies_across_services(self, availability: AvailabilityService) -> None:
        assert "10:30" not in starts(availability.available_slots(BEARD, TOMORROW))

    def test_rn06_cancelled_appointment_frees_the_slot(
        self,
        availability: AvailabilityService,
        appointments: FakeAppointmentRepository,
        existing: Appointment,
    ) -> None:
        appointments.update_status(existing.id or 0, AppointmentStatus.CANCELLED)

        assert len(availability.available_slots(HAIRCUT, TOMORROW)) == 20

    def test_other_days_are_not_affected(self, availability: AvailabilityService) -> None:
        assert len(availability.available_slots(HAIRCUT, TOMORROW + timedelta(days=1))) == 20

    def test_booking_outside_business_hours_still_blocks_overlapping_slots(
        self, availability: AvailabilityService, appointments: FakeAppointmentRepository
    ) -> None:
        book(appointments, at(TOMORROW, 7, 30), 60)

        assert starts(availability.available_slots(HAIRCUT, TOMORROW))[0] == "08:30"

    def test_fully_booked_day_has_no_slots(
        self, availability: AvailabilityService, appointments: FakeAppointmentRepository
    ) -> None:
        book(appointments, at(TOMORROW, 8), 120)
        book(appointments, at(TOMORROW, 11, 30), 390)

        assert availability.available_slots(HAIRCUT, TOMORROW) == []


class TestRules:
    def test_rn02_unknown_service(self, availability: AvailabilityService) -> None:
        with pytest.raises(ServiceNotFound):
            availability.available_slots(99, TOMORROW)

    def test_every_offered_slot_can_be_booked(
        self,
        availability: AvailabilityService,
        appointments: FakeAppointmentRepository,
        services: FakeServiceRepository,
        clock: FixedClock,
    ) -> None:
        book(appointments, at(TOMORROW, 13), 45)
        slots = availability.available_slots(MANICURE, TOMORROW)
        assert slots

        for slot in slots:
            agenda = FakeAppointmentRepository()
            for existing in appointments.list_all():
                agenda.add(existing)
            created = AppointmentService(agenda, services, clock).create(
                "Maria", "maria@example.com", MANICURE, slot.start_at
            )
            assert (created.start_at, created.end_at) == (slot.start_at, slot.end_at)
