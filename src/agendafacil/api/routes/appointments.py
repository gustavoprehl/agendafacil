"""Appointment routes. Contract (schemas, status codes) is final.

Implemented: POST (issue #6), availability (issue #7). Still 501: list/get/cancel (issue #8).
"""

from datetime import date
from typing import Annotated, NoReturn

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from agendafacil.api.dependencies import get_appointment_service, get_availability_service
from agendafacil.schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AvailabilityOut,
    AvailabilitySlot,
)
from agendafacil.schemas.error import ErrorResponse
from agendafacil.services.appointment_service import AppointmentService
from agendafacil.services.availability_service import AvailabilityService

router = APIRouter(prefix="/appointments", tags=["appointments"])

AppointmentId = Annotated[int, Path(gt=0, description="Id do agendamento")]
AppointmentServiceDep = Annotated[AppointmentService, Depends(get_appointment_service)]
AvailabilityServiceDep = Annotated[AvailabilityService, Depends(get_availability_service)]

_NOT_IMPLEMENTED = {status.HTTP_501_NOT_IMPLEMENTED: {"model": ErrorResponse}}
_VALIDATION = {status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse}}
_NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}}
_CONFLICT = {status.HTTP_409_CONFLICT: {"model": ErrorResponse}}
_UNAVAILABLE = {status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ErrorResponse}}


def _not_implemented(requirement: str) -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"{requirement} ainda não implementado.",
    )


# Declared before "/{appointment_id}" so "availability" is not parsed as an id.
@router.get(
    "/availability",
    response_model=AvailabilityOut,
    summary="RF05 – Consultar horários disponíveis",
    responses={**_VALIDATION, **_NOT_FOUND, **_UNAVAILABLE},
)
def get_availability(
    service_id: Annotated[int, Query(gt=0, description="Id do serviço")],
    day: Annotated[date, Query(alias="date", description="Data no formato YYYY-MM-DD")],
    availability: AvailabilityServiceDep,
) -> AvailabilityOut:
    """RN02 serviço cadastrado · RN04 sem conflito com agendamento ativo · RN06 cancelado libera."""
    slots = availability.available_slots(service_id, day)
    return AvailabilityOut(
        service_id=service_id,
        date=day,
        slots=[AvailabilitySlot(start_at=s.start_at, end_at=s.end_at) for s in slots],
    )


@router.post(
    "",
    response_model=AppointmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="RF02 – Realizar agendamento",
    responses={**_VALIDATION, **_NOT_FOUND, **_CONFLICT, **_UNAVAILABLE},
)
def create_appointment(
    payload: AppointmentCreate, appointments: AppointmentServiceDep
) -> AppointmentOut:
    """RN01 nome/contato · RN02 serviço cadastrado · RN03 sem data passada ·
    RN04 sem sobreposição com agendamento ativo · RN07 confirma só após validar tudo."""
    created = appointments.create(
        customer_name=payload.customer_name,
        customer_contact=payload.customer_contact,
        service_id=payload.service_id,
        start_at=payload.start_at,
    )
    return AppointmentOut.model_validate(created)


@router.get(
    "",
    response_model=list[AppointmentOut],
    summary="RF03 – Listar agendamentos",
    responses={**_UNAVAILABLE, **_NOT_IMPLEMENTED},
)
def list_appointments() -> list[AppointmentOut]:
    _not_implemented("RF03")


@router.get(
    "/{appointment_id}",
    response_model=AppointmentOut,
    summary="RF03 – Consultar agendamento por id",
    responses={**_NOT_FOUND, **_UNAVAILABLE, **_NOT_IMPLEMENTED},
)
def get_appointment(appointment_id: AppointmentId) -> AppointmentOut:
    _not_implemented("RF03")


@router.patch(
    "/{appointment_id}/cancel",
    response_model=AppointmentOut,
    summary="RF04 – Cancelar agendamento",
    responses={**_NOT_FOUND, **_CONFLICT, **_UNAVAILABLE, **_NOT_IMPLEMENTED},
)
def cancel_appointment(appointment_id: AppointmentId) -> AppointmentOut:
    _not_implemented("RF04")
