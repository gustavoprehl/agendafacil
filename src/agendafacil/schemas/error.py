from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    field: str = Field(examples=["customer_name"])
    message: str = Field(examples=["Field required"])


class ErrorBody(BaseModel):
    code: str = Field(examples=["SLOT_UNAVAILABLE"])
    message: str = Field(examples=["O horário solicitado conflita com outro agendamento."])
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody
