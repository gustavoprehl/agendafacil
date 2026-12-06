"""Service catalog use cases (RF01)."""

from agendafacil.domain.entities import Service
from agendafacil.domain.exceptions import ServiceNotFound
from agendafacil.repositories.interfaces import ServiceRepository


class CatalogService:
    def __init__(self, services: ServiceRepository) -> None:
        self._services = services

    def list_services(self) -> list[Service]:
        """RF01 – every registered service, ordered by id."""
        return self._services.list_all()

    def get_service(self, service_id: int) -> Service:
        """RN02 – raises ``ServiceNotFound`` for unknown ids."""
        service = self._services.get_by_id(service_id)
        if service is None:
            raise ServiceNotFound(service_id)
        return service
