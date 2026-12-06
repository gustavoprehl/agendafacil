"""Domain entities: plain dataclasses, independent of FastAPI and SQLAlchemy."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from agendafacil.domain.enums import AppointmentStatus


@dataclass(frozen=True, slots=True)
class Service:
    name: str
    description: str
    price: Decimal
    duration_minutes: int
    id: int | None = None


@dataclass(slots=True)
class Appointment:
    """A booking for the half-open interval ``[start_at, end_at)``.

    ``end_at`` is ``start_at + service.duration_minutes`` (RN04).
    Datetimes are always timezone-aware.
    """

    customer_name: str
    customer_contact: str
    service_id: int
    start_at: datetime
    end_at: datetime
    status: AppointmentStatus = AppointmentStatus.CONFIRMED
    id: int | None = None
    created_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class TimeSlot:
    """A candidate interval ``[start_at, end_at)`` returned by the availability query (RF05)."""

    start_at: datetime
    end_at: datetime
