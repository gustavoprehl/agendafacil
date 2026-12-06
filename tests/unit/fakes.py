"""In-memory repository doubles that honour the Protocols in ``repositories/interfaces.py``."""

from dataclasses import replace
from datetime import datetime

from agendafacil.domain.entities import Appointment, Service
from agendafacil.domain.enums import AppointmentStatus


class FakeServiceRepository:
    def __init__(self, services: list[Service] | None = None) -> None:
        self._items: dict[int, Service] = {}
        for service in services or []:
            self.add(service)

    def list_all(self) -> list[Service]:
        return [self._items[key] for key in sorted(self._items)]

    def get_by_id(self, service_id: int) -> Service | None:
        return self._items.get(service_id)

    def add(self, service: Service) -> Service:
        stored = replace(service, id=len(self._items) + 1)
        self._items[stored.id] = stored  # type: ignore[index]
        return stored


class FakeAppointmentRepository:
    """Full in-memory implementation – reusable by the RF03/RF04/RF05 tests (#7, #8)."""

    def __init__(self) -> None:
        self._items: dict[int, Appointment] = {}

    def add(self, appointment: Appointment) -> Appointment:
        stored = replace(appointment, id=len(self._items) + 1)
        self._items[stored.id] = stored  # type: ignore[index]
        return stored

    def get_by_id(self, appointment_id: int) -> Appointment | None:
        return self._items.get(appointment_id)

    def list_all(self) -> list[Appointment]:
        return sorted(self._items.values(), key=lambda a: a.start_at)

    def list_active_between(self, start: datetime, end: datetime) -> list[Appointment]:
        return [
            a
            for a in self.list_all()
            if a.status is AppointmentStatus.CONFIRMED and a.start_at < end and start < a.end_at
        ]

    def has_active_overlap(self, start: datetime, end: datetime) -> bool:
        return bool(self.list_active_between(start, end))

    def update_status(self, appointment_id: int, status: AppointmentStatus) -> Appointment:
        updated = replace(self._items[appointment_id], status=status)
        self._items[appointment_id] = updated
        return updated
