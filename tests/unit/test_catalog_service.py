from decimal import Decimal

import pytest

from agendafacil.domain.entities import Service
from agendafacil.domain.exceptions import ServiceNotFound
from agendafacil.seed import DEFAULT_SERVICES, seed_services
from agendafacil.services.catalog_service import CatalogService
from tests.unit.fakes import FakeServiceRepository

HAIRCUT = Service(name="Corte", description="d", price=Decimal("45.00"), duration_minutes=30)
MASSAGE = Service(name="Massagem", description="d", price=Decimal("120.00"), duration_minutes=90)


class TestCatalogService:
    def test_lists_every_service_in_id_order(self) -> None:
        catalog = CatalogService(FakeServiceRepository([HAIRCUT, MASSAGE]))

        services = catalog.list_services()

        assert [s.name for s in services] == ["Corte", "Massagem"]
        assert [s.id for s in services] == [1, 2]

    def test_lists_nothing_when_catalog_is_empty(self) -> None:
        assert CatalogService(FakeServiceRepository()).list_services() == []

    def test_get_service_returns_registered_service(self) -> None:
        catalog = CatalogService(FakeServiceRepository([HAIRCUT, MASSAGE]))

        service = catalog.get_service(2)

        assert service.name == "Massagem"
        assert service.duration_minutes == 90

    def test_get_service_raises_for_unknown_id(self) -> None:
        catalog = CatalogService(FakeServiceRepository([HAIRCUT]))

        with pytest.raises(ServiceNotFound) as exc_info:
            catalog.get_service(99)

        assert exc_info.value.service_id == 99
        assert exc_info.value.code == "SERVICE_NOT_FOUND"


class TestSeed:
    def test_seeds_the_four_default_services(self) -> None:
        repo = FakeServiceRepository()

        created = seed_services(repo)

        assert created == 4
        assert {(s.name, s.duration_minutes) for s in repo.list_all()} == {
            ("Corte de cabelo", 30),
            ("Barba", 30),
            ("Manicure", 60),
            ("Massagem", 90),
        }

    def test_is_idempotent(self) -> None:
        repo = FakeServiceRepository()
        seed_services(repo)

        assert seed_services(repo) == 0
        assert len(repo.list_all()) == len(DEFAULT_SERVICES)

    def test_only_adds_missing_services(self) -> None:
        repo = FakeServiceRepository([DEFAULT_SERVICES[0]])

        assert seed_services(repo) == len(DEFAULT_SERVICES) - 1
