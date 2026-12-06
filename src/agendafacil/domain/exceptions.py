"""Domain and infrastructure exceptions. HTTP translation lives in ``core/errors.py``."""

from datetime import datetime
from typing import ClassVar


class AgendaFacilError(Exception):
    """Base class for every expected application error."""

    code: ClassVar[str] = "APP_ERROR"
    default_message: ClassVar[str] = "Erro na aplicação."

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


# ---------------------------------------------------------------- domain (business rules)
class DomainError(AgendaFacilError):
    code = "DOMAIN_ERROR"


class ServiceNotFound(DomainError):
    """RN02 – only registered services can be scheduled."""

    code = "SERVICE_NOT_FOUND"

    def __init__(self, service_id: int) -> None:
        self.service_id = service_id
        super().__init__(f"Serviço {service_id} não encontrado.")


class AppointmentNotFound(DomainError):
    """RN05 – only existing appointments can be cancelled / retrieved."""

    code = "APPOINTMENT_NOT_FOUND"

    def __init__(self, appointment_id: int) -> None:
        self.appointment_id = appointment_id
        super().__init__(f"Agendamento {appointment_id} não encontrado.")


class SlotUnavailable(DomainError):
    """RN04 – the requested interval overlaps an active appointment."""

    code = "SLOT_UNAVAILABLE"

    def __init__(self, start_at: datetime, end_at: datetime) -> None:
        self.start_at = start_at
        self.end_at = end_at
        super().__init__(
            f"O horário de {start_at.isoformat()} a {end_at.isoformat()} "
            "conflita com outro agendamento."
        )


class PastDateNotAllowed(DomainError):
    """RN03 – appointments cannot start in the past."""

    code = "PAST_DATE_NOT_ALLOWED"

    def __init__(self, start_at: datetime) -> None:
        self.start_at = start_at
        super().__init__(f"Não é possível agendar para uma data passada ({start_at.isoformat()}).")


class AppointmentAlreadyCancelled(DomainError):
    """RN05 – a cancelled appointment cannot be cancelled again."""

    code = "APPOINTMENT_ALREADY_CANCELLED"

    def __init__(self, appointment_id: int) -> None:
        self.appointment_id = appointment_id
        super().__init__(f"O agendamento {appointment_id} já está cancelado.")


# ---------------------------------------------------------------- infrastructure
class InfrastructureError(AgendaFacilError):
    code = "INFRASTRUCTURE_ERROR"
    default_message = "Serviço temporariamente indisponível."


class PersistenceError(InfrastructureError):
    """Raised by repositories / the unit of work when the database fails (RN07, Fault Injection)."""

    code = "PERSISTENCE_ERROR"
    default_message = "Falha ao acessar o banco de dados. Tente novamente mais tarde."
