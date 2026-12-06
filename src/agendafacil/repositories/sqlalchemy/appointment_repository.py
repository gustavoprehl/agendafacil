"""SQLAlchemy AppointmentRepository.

Implemented: ``add`` and ``has_active_overlap`` (issue #6); ``list_active_between`` (issue #7).
Pending: ``get_by_id``, ``list_all`` and ``update_status`` (issue #8).
"""

from datetime import datetime

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from agendafacil.domain.entities import Appointment
from agendafacil.domain.enums import AppointmentStatus
from agendafacil.repositories.sqlalchemy.errors import translate_db_errors
from agendafacil.repositories.sqlalchemy.models import AppointmentModel


def _to_entity(model: AppointmentModel) -> Appointment:
    return Appointment(
        id=model.id,
        customer_name=model.customer_name,
        customer_contact=model.customer_contact,
        service_id=model.service_id,
        start_at=model.start_at,
        end_at=model.end_at,
        status=AppointmentStatus(model.status),
        created_at=model.created_at,
    )


class SqlAlchemyAppointmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @translate_db_errors
    def add(self, appointment: Appointment) -> Appointment:
        model = AppointmentModel(
            customer_name=appointment.customer_name,
            customer_contact=appointment.customer_contact,
            service_id=appointment.service_id,
            start_at=appointment.start_at,
            end_at=appointment.end_at,
            status=appointment.status.value,
        )
        if appointment.created_at is not None:
            model.created_at = appointment.created_at
        self._session.add(model)
        self._session.flush()  # assigns id/created_at; commit happens at the end of the request
        return _to_entity(model)

    @translate_db_errors
    def has_active_overlap(self, start: datetime, end: datetime) -> bool:
        # Half-open intervals [a, b) and [start, end) overlap iff a < end and start < b (RN04).
        query = select(
            exists().where(
                AppointmentModel.status == AppointmentStatus.CONFIRMED.value,
                AppointmentModel.start_at < end,
                AppointmentModel.end_at > start,
            )
        )
        return bool(self._session.scalar(query))

    def get_by_id(self, appointment_id: int) -> Appointment | None:
        raise NotImplementedError("Issue #8 – RF03")

    def list_all(self) -> list[Appointment]:
        raise NotImplementedError("Issue #8 – RF03")

    @translate_db_errors
    def list_active_between(self, start: datetime, end: datetime) -> list[Appointment]:
        query = (
            select(AppointmentModel)
            .where(
                AppointmentModel.status == AppointmentStatus.CONFIRMED.value,
                AppointmentModel.start_at < end,
                AppointmentModel.end_at > start,
            )
            .order_by(AppointmentModel.start_at)
        )
        return [_to_entity(model) for model in self._session.scalars(query)]

    def update_status(self, appointment_id: int, status: AppointmentStatus) -> Appointment:
        raise NotImplementedError("Issue #8 – RF04")
