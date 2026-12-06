"""Single place that translates exceptions into the standard JSON error response.

Format: ``{"error": {"code": "SLOT_UNAVAILABLE", "message": "...", "details": [...]}}``.
Stack traces are logged, never returned.
"""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from agendafacil.core.logging import get_logger
from agendafacil.domain.exceptions import (
    AgendaFacilError,
    AppointmentAlreadyCancelled,
    AppointmentNotFound,
    InfrastructureError,
    PastDateNotAllowed,
    ServiceNotFound,
    SlotUnavailable,
)
from agendafacil.schemas.error import ErrorBody, ErrorDetail, ErrorResponse

logger = get_logger("errors")

STATUS_BY_ERROR: dict[type[AgendaFacilError], int] = {
    ServiceNotFound: HTTPStatus.NOT_FOUND,
    AppointmentNotFound: HTTPStatus.NOT_FOUND,
    SlotUnavailable: HTTPStatus.CONFLICT,
    AppointmentAlreadyCancelled: HTTPStatus.CONFLICT,
    PastDateNotAllowed: HTTPStatus.UNPROCESSABLE_ENTITY,
    InfrastructureError: HTTPStatus.SERVICE_UNAVAILABLE,
}

HTTP_CODES: dict[int, str] = {
    HTTPStatus.NOT_FOUND: "NOT_FOUND",
    HTTPStatus.METHOD_NOT_ALLOWED: "METHOD_NOT_ALLOWED",
    HTTPStatus.NOT_IMPLEMENTED: "NOT_IMPLEMENTED",
}


def status_for(exc: AgendaFacilError) -> int:
    for cls in type(exc).__mro__:
        if cls in STATUS_BY_ERROR:
            return STATUS_BY_ERROR[cls]
    return HTTPStatus.INTERNAL_SERVER_ERROR


def error_response(
    status_code: int, code: str, message: str, details: list[ErrorDetail] | None = None
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=body.model_dump(exclude_none=True))


async def handle_app_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AgendaFacilError)
    status_code = status_for(exc)
    if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        logger.error("infrastructure failure: %s", exc.code, exc_info=exc)
    else:
        logger.info("business rule rejected request: %s", exc.code)
    return error_response(status_code, exc.code, exc.message)


async def handle_validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    details = [
        ErrorDetail(
            field=".".join(str(part) for part in err.get("loc", ()) if part != "body"),
            message=str(err.get("msg", "")),
        )
        for err in exc.errors()
    ]
    return error_response(
        HTTPStatus.UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Os dados enviados são inválidos.",
        details,
    )


async def handle_http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    code = HTTP_CODES.get(exc.status_code, "HTTP_ERROR")
    return error_response(exc.status_code, code, str(exc.detail))


async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    logger.error("unexpected error", exc_info=exc)
    return error_response(
        HTTPStatus.INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "Erro interno inesperado."
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AgendaFacilError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
