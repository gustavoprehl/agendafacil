"""Appointment routes. Contract (schemas, status codes) is final; handlers return 501 until
issues #6, #7 and #8 are implemented."""

from datetime import date
from typing import Annotated, NoReturn

from fastapi import APIRouter, HTTPException, Path, Query, status

from agendafacil.schemas.appointment import AppointmentCreate, AppointmentOut, AvailabilityOut
from agendafacil.schemas.error import ErrorResponse

router = APIRouter(prefix="/appointments", tags=["appointments"])

AppointmentId = Annotated[int, Path(gt=0, description="Id do agendamento")]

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
    responses={**_VALIDATION, **_NOT_FOUND, **_UNAVAILABLE, **_NOT_IMPLEMENTED},
)
def get_availability(
    service_id: Annotated[int, Query(gt=0, description="Id do serviço")],
    day: Annotated[date, Query(alias="date", description="Data no formato YYYY-MM-DD")],
) -> AvailabilityOut:
    _not_implemented("RF05")


@router.post(
    "",
    response_model=AppointmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="RF02 – Realizar agendamento",
    responses={**_VALIDATION, **_NOT_FOUND, **_CONFLICT, **_UNAVAILABLE, **_NOT_IMPLEMENTED},
)
def create_appointment(payload: AppointmentCreate) -> AppointmentOut:
    _not_implemented("RF02")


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
