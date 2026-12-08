"""FastAPI dependency wiring.

Every collaborator is resolved through ``Depends`` so tests (and the Fault Injection suite)
can swap any of them with ``app.dependency_overrides[get_x] = ...``.
"""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from agendafacil.core.clock import Clock
from agendafacil.core.config import Settings
from agendafacil.core.database import Database
from agendafacil.repositories.interfaces import AppointmentRepository, ServiceRepository
from agendafacil.repositories.sqlalchemy.appointment_repository import (
    SqlAlchemyAppointmentRepository,
)
from agendafacil.repositories.sqlalchemy.service_repository import SqlAlchemyServiceRepository
from agendafacil.services.appointment_service import AppointmentService
from agendafacil.services.availability_service import AvailabilityService
from agendafacil.services.catalog_service import CatalogService


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_database(request: Request) -> Database:
    return request.app.state.database


def get_clock(request: Request) -> Clock:
    return request.app.state.clock


def get_session(database: Annotated[Database, Depends(get_database)]) -> Iterator[Session]:
    """One transaction per request: commit on success, rollback on any error (RN07)."""
    with database.session_scope() as session:
        yield session


# scope="function": the commit runs when the endpoint returns, *before* the response is sent.
# With the default ("request") the commit would run after the response, so a commit failure
# would reach the client as 200/201 even though nothing was stored (found by FI-02, issue #18).
SessionDep = Annotated[Session, Depends(get_session, scope="function")]


def get_service_repository(session: SessionDep) -> ServiceRepository:
    return SqlAlchemyServiceRepository(session)


def get_appointment_repository(session: SessionDep) -> AppointmentRepository:
    return SqlAlchemyAppointmentRepository(session)


ServiceRepoDep = Annotated[ServiceRepository, Depends(get_service_repository)]
AppointmentRepoDep = Annotated[AppointmentRepository, Depends(get_appointment_repository)]
ClockDep = Annotated[Clock, Depends(get_clock)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_catalog_service(services: ServiceRepoDep) -> CatalogService:
    return CatalogService(services)


def get_appointment_service(
    appointments: AppointmentRepoDep, services: ServiceRepoDep, clock: ClockDep
) -> AppointmentService:
    return AppointmentService(appointments, services, clock)


def get_availability_service(
    appointments: AppointmentRepoDep,
    services: ServiceRepoDep,
    clock: ClockDep,
    settings: SettingsDep,
) -> AvailabilityService:
    return AvailabilityService(
        appointments,
        services,
        clock,
        business_open=settings.business_open,
        business_close=settings.business_close,
        slot_minutes=settings.slot_minutes,
    )
