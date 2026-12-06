from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from agendafacil import __version__
from agendafacil.api.dependencies import get_database
from agendafacil.core.database import Database

router = APIRouter(tags=["health"])


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    database: Literal["ok", "unavailable"]


@router.get(
    "/health",
    response_model=HealthOut,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthOut}},
)
def health(database: Annotated[Database, Depends(get_database)], response: Response) -> HealthOut:
    """Liveness/readiness probe (also checks the database connection)."""
    if database.is_available():
        return HealthOut(status="ok", version=__version__, database="ok")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return HealthOut(status="degraded", version=__version__, database="unavailable")
