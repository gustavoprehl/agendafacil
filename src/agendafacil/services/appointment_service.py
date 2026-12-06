"""Appointment use cases (RF02, RF03, RF04). Skeleton – implemented in issues #6, #8 and #9."""

from datetime import datetime

from agendafacil.core.clock import Clock
from agendafacil.domain.entities import Appointment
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
        """RF02 – validates RN01, RN02, RN03, RN04 and persists atomically (RN07)."""
        raise NotImplementedError("Issue #6 / #7")

    def list_appointments(self) -> list[Appointment]:
        """RF03 – list."""
        raise NotImplementedError("Issue #8")

    def get(self, appointment_id: int) -> Appointment:
        """RF03 – by id; raises AppointmentNotFound."""
        raise NotImplementedError("Issue #8")

    def cancel(self, appointment_id: int) -> Appointment:
        """RF04 – RN05/RN06; raises AppointmentNotFound / AppointmentAlreadyCancelled."""
        raise NotImplementedError("Issue #9")
