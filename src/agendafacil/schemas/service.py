from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    name: str = Field(examples=["Corte de cabelo"])
    description: str = Field(examples=["Corte masculino ou feminino com finalização."])
    price: Money = Field(examples=[45.0])
    duration_minutes: int = Field(examples=[30])
