from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from agendafacil.domain.enums import AppointmentStatus


class AppointmentCreate(BaseModel):
    """RF02 request body. ``start_at`` is ISO 8601; a naive value is read in the local timezone."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "customer_name": "Maria Silva",
                    "customer_contact": "maria@example.com",
                    "service_id": 1,
                    "start_at": "2027-01-15T10:00:00-03:00",
                }
            ]
        },
    )

    customer_name: str = Field(min_length=2, max_length=120)  # RN01
    customer_contact: str = Field(min_length=5, max_length=120)  # RN01
    service_id: int = Field(gt=0)  # RN02
    start_at: datetime  # RN03 / RN04


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    customer_contact: str
    service_id: int
    start_at: datetime
    end_at: datetime
    status: AppointmentStatus
    created_at: datetime | None = None


class AvailabilitySlot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    start_at: datetime
    end_at: datetime


class AvailabilityOut(BaseModel):
    service_id: int
    date: date
    slots: list[AvailabilitySlot]
