"""Repository contracts (DIP). Services depend on these Protocols, never on SQLAlchemy.

Any implementation must raise ``PersistenceError`` on infrastructure failures; this is the
seam used by the Fault Injection tests to plug in failing doubles.
"""

from datetime import datetime
from typing import Protocol

from agendafacil.domain.entities import Appointment, Service
from agendafacil.domain.enums import AppointmentStatus


class ServiceRepository(Protocol):
    def list_all(self) -> list[Service]:
        """All registered services, ordered by id."""
        ...

    def get_by_id(self, service_id: int) -> Service | None: ...

    def add(self, service: Service) -> Service:
        """Persist a new service (used by the seed) and return it with its id."""
        ...


class AppointmentRepository(Protocol):
    def add(self, appointment: Appointment) -> Appointment:
        """Persist a new appointment and return it with id/created_at filled in."""
        ...

    def get_by_id(self, appointment_id: int) -> Appointment | None: ...

    def list_all(self) -> list[Appointment]:
        """All appointments, ordered by start_at."""
        ...

    def list_active_between(self, start: datetime, end: datetime) -> list[Appointment]:
        """CONFIRMED appointments whose interval overlaps ``[start, end)`` (RN04 / RF05)."""
        ...

    def has_active_overlap(self, start: datetime, end: datetime) -> bool:
        """True if any CONFIRMED appointment overlaps ``[start, end)`` (RN04)."""
        ...

    def update_status(self, appointment_id: int, status: AppointmentStatus) -> Appointment:
        """Change the status of an existing appointment (RF04)."""
        ...
