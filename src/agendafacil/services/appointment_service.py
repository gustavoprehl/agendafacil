"""Appointment use cases (RF02, RF03, RF04).

``create`` (issue #6), ``list_appointments``/``get``/``cancel`` (issue #8).
"""

from dataclasses import replace
from datetime import datetime, timedelta, tzinfo

from agendafacil.core.clock import Clock
from agendafacil.domain.entities import Appointment
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.domain.exceptions import (
    AppointmentAlreadyCancelled,
    AppointmentNotFound,
    PastDateNotAllowed,
    ServiceNotFound,
    SlotUnavailable,
)
from agendafacil.repositories.interfaces import AppointmentRepository, ServiceRepository


class AppointmentService:
    def __init__(
        self,
        appointments: AppointmentRepository,
        services: ServiceRepository,
        clock: Clock,
    ) -> None:
        self._appointments = appointments
        self._services = services
        self._clock = clock

    def create(
        self,
        customer_name: str,
        customer_contact: str,
        service_id: int,
        start_at: datetime,
    ) -> Appointment:
        """RF02. RN01 is enforced by the request schema; the remaining rules are checked here,
        all *before* anything is persisted (RN07)."""
        now = self._clock.now()
        start = self._as_local(start_at, now.tzinfo)

        service = self._services.get_by_id(service_id)
        if service is None:  # RN02
            raise ServiceNotFound(service_id)

        if start < now:  # RN03
            raise PastDateNotAllowed(start)

        end = start + timedelta(minutes=service.duration_minutes)
        if self._appointments.has_active_overlap(start, end):  # RN04
            raise SlotUnavailable(start, end)

        created = self._appointments.add(
            Appointment(
                customer_name=customer_name,
                customer_contact=customer_contact,
                service_id=service_id,
                start_at=start,
                end_at=end,
                status=AppointmentStatus.CONFIRMED,  # RN07: only after every validation
                created_at=now,
            )
        )
        return self._localize(created, now.tzinfo)

    def list_appointments(self) -> list[Appointment]:
        """RF03 – every appointment, ordered by start."""
        tz = self._clock.now().tzinfo
        return [self._localize(a, tz) for a in self._appointments.list_all()]

    def get(self, appointment_id: int) -> Appointment:
        """RF03 – by id; raises AppointmentNotFound."""
        return self._localize(self._find(appointment_id), self._clock.now().tzinfo)

    def cancel(self, appointment_id: int) -> Appointment:
        """RF04. RN05: only an existing, non-cancelled appointment can be cancelled.
        RN06: once CANCELLED it no longer counts as active, so the slot is free again."""
        appointment = self._find(appointment_id)
        if appointment.status is AppointmentStatus.CANCELLED:  # RN05
            raise AppointmentAlreadyCancelled(appointment_id)
        updated = self._appointments.update_status(appointment_id, AppointmentStatus.CANCELLED)
        return self._localize(updated, self._clock.now().tzinfo)

    def _find(self, appointment_id: int) -> Appointment:
        appointment = self._appointments.get_by_id(appointment_id)
        if appointment is None:  # RN05
            raise AppointmentNotFound(appointment_id)
        return appointment

    @staticmethod
    def _as_local(value: datetime, tz: tzinfo | None) -> datetime:
        """Naive input is read in the local timezone; aware input is converted to it."""
        return value.replace(tzinfo=tz) if value.tzinfo is None else value.astimezone(tz)

    @staticmethod
    def _localize(appointment: Appointment, tz: tzinfo | None) -> Appointment:
        """The database returns UTC; the API answers in the local timezone."""
        return replace(
            appointment,
            start_at=appointment.start_at.astimezone(tz),
            end_at=appointment.end_at.astimezone(tz),
            created_at=appointment.created_at.astimezone(tz) if appointment.created_at else None,
        )
