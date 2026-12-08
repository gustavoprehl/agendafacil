"""Appointment routes: RF02 create (#6), RF05 availability (#7), RF03/RF04 (#8)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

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

_VALIDATION = {status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse}}
_NOT_FOUND = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}}
_CONFLICT = {status.HTTP_409_CONFLICT: {"model": ErrorResponse}}
_UNAVAILABLE = {status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ErrorResponse}}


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
    responses={**_UNAVAILABLE},
)
def list_appointments(appointments: AppointmentServiceDep) -> list[AppointmentOut]:
    """Todos os agendamentos (inclusive cancelados), ordenados pelo início."""
    return [AppointmentOut.model_validate(a) for a in appointments.list_appointments()]


@router.get(
    "/{appointment_id}",
    response_model=AppointmentOut,
    summary="RF03 – Consultar agendamento por id",
    responses={**_NOT_FOUND, **_UNAVAILABLE},
)
def get_appointment(
    appointment_id: AppointmentId, appointments: AppointmentServiceDep
) -> AppointmentOut:
    """RN05 – id inexistente → 404 APPOINTMENT_NOT_FOUND."""
    return AppointmentOut.model_validate(appointments.get(appointment_id))


@router.patch(
    "/{appointment_id}/cancel",
    response_model=AppointmentOut,
    summary="RF04 – Cancelar agendamento",
    responses={**_NOT_FOUND, **_CONFLICT, **_UNAVAILABLE},
)
def cancel_appointment(
    appointment_id: AppointmentId, appointments: AppointmentServiceDep
) -> AppointmentOut:
    """RN05 só cancela agendamento existente e ativo (409 se já cancelado) ·
    RN06 o horário cancelado volta a ficar disponível."""
    return AppointmentOut.model_validate(appointments.cancel(appointment_id))
