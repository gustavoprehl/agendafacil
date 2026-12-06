"""Availability use case (RF05 / RN04 / RN06)."""

from datetime import date, datetime, time, timedelta

from agendafacil.core.clock import Clock
from agendafacil.domain.entities import Appointment, TimeSlot
from agendafacil.domain.exceptions import ServiceNotFound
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
        service = self._services.get_by_id(service_id)
        if service is None:  # RN02
            raise ServiceNotFound(service_id)

        now = self._clock.now()
        opening = datetime.combine(day, self._business_open, tzinfo=now.tzinfo)
        closing = datetime.combine(day, self._business_close, tzinfo=now.tzinfo)
        if closing <= now:
            return []

        busy = self._appointments.list_active_between(opening, closing)
        duration = timedelta(minutes=service.duration_minutes)
        step = timedelta(minutes=self._slot_minutes)

        slots: list[TimeSlot] = []
        start = opening
        while start + duration <= closing:
            end = start + duration
            if start >= now and not _overlaps_any(start, end, busy):  # RN03 / RN04
                slots.append(TimeSlot(start_at=start, end_at=end))
            start += step
        return slots


def _overlaps_any(start: datetime, end: datetime, busy: list[Appointment]) -> bool:
    return any(a.start_at < end and start < a.end_at for a in busy)
