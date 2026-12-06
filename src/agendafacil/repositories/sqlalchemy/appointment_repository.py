"""SQLAlchemy AppointmentRepository – signatures only; implemented in issues #6, #7, #8 and #9."""

from datetime import datetime

from sqlalchemy.orm import Session

from agendafacil.domain.entities import Appointment
from agendafacil.domain.enums import AppointmentStatus


class SqlAlchemyAppointmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, appointment: Appointment) -> Appointment:
        raise NotImplementedError("Issue #6 – RF02")

    def get_by_id(self, appointment_id: int) -> Appointment | None:
        raise NotImplementedError("Issue #8 – RF03")

    def list_all(self) -> list[Appointment]:
        raise NotImplementedError("Issue #8 – RF03")

    def list_active_between(self, start: datetime, end: datetime) -> list[Appointment]:
        raise NotImplementedError("Issue #7 – RF05")

    def has_active_overlap(self, start: datetime, end: datetime) -> bool:
        raise NotImplementedError("Issue #7 – RN04")

    def update_status(self, appointment_id: int, status: AppointmentStatus) -> Appointment:
        raise NotImplementedError("Issue #9 – RF04")
