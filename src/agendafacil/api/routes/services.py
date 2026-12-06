from typing import Annotated

from fastapi import APIRouter, Depends, status

from agendafacil.api.dependencies import get_catalog_service
from agendafacil.schemas.error import ErrorResponse
from agendafacil.schemas.service import ServiceOut
from agendafacil.services.catalog_service import CatalogService

router = APIRouter(prefix="/services", tags=["services"])


@router.get(
    "",
    response_model=list[ServiceOut],
    summary="RF01 – Consultar serviços",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ErrorResponse}},
)
def list_services(
    catalog: Annotated[CatalogService, Depends(get_catalog_service)],
) -> list[ServiceOut]:
    return [ServiceOut.model_validate(service) for service in catalog.list_services()]
