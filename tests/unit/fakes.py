"""In-memory repository doubles that honour the Protocols in ``repositories/interfaces.py``."""

from dataclasses import replace

from agendafacil.domain.entities import Service


class FakeServiceRepository:
    def __init__(self, services: list[Service] | None = None) -> None:
        self._items: dict[int, Service] = {}
        for service in services or []:
            self.add(service)

    def list_all(self) -> list[Service]:
        return [self._items[key] for key in sorted(self._items)]

    def get_by_id(self, service_id: int) -> Service | None:
        return self._items.get(service_id)

    def add(self, service: Service) -> Service:
        stored = replace(service, id=len(self._items) + 1)
        self._items[stored.id] = stored  # type: ignore[index]
        return stored
