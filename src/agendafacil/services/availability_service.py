"""Availability use case (RF05 / RN04). Skeleton – implemented in issue #7."""

from datetime import date, time

from agendafacil.core.clock import Clock
from agendafacil.domain.entities import TimeSlot
from agendafacil.repositories.interfaces import AppointmentRepository, ServiceRepository


class AvailabilityService:
    def __init__(
        self,
        appointments: AppointmentRepository,
        services: ServiceRepository,
        clock: Clock,
        *,
        business_open: time,
        business_close: time,
        slot_minutes: int,
    ) -> None:
        self._appointments = appointments
        self._services = services
        self._clock = clock
        self._business_open = business_open
        self._business_close = business_close
        self._slot_minutes = slot_minutes

    def available_slots(self, service_id: int, day: date) -> list[TimeSlot]:
        """Free ``[start, start + duration)`` slots inside business hours, not in the past."""
        raise NotImplementedError("Issue #7")
