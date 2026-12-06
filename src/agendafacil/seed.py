"""Seed of pre-registered services (there is no service CRUD).

Run standalone with ``python -m agendafacil.seed``; the API also runs it on startup when
``AGENDAFACIL_SEED_ON_STARTUP=true``. Idempotent: existing services (by name) are kept.
"""

from decimal import Decimal

from agendafacil.core.config import get_settings
from agendafacil.core.database import Database
from agendafacil.core.logging import configure_logging, get_logger
from agendafacil.domain.entities import Service
from agendafacil.repositories.interfaces import ServiceRepository
from agendafacil.repositories.sqlalchemy.service_repository import SqlAlchemyServiceRepository

DEFAULT_SERVICES: tuple[Service, ...] = (
    Service(
        name="Corte de cabelo",
        description="Corte masculino ou feminino com finalização.",
        price=Decimal("45.00"),
        duration_minutes=30,
    ),
    Service(
        name="Barba",
        description="Aparo e modelagem de barba com toalha quente.",
        price=Decimal("30.00"),
        duration_minutes=30,
    ),
    Service(
        name="Manicure",
        description="Cutilagem, lixamento e esmaltação.",
        price=Decimal("40.00"),
        duration_minutes=60,
    ),
    Service(
        name="Massagem",
        description="Massagem relaxante corporal.",
        price=Decimal("120.00"),
        duration_minutes=90,
    ),
)

logger = get_logger("seed")


def seed_services(
    repository: ServiceRepository, services: tuple[Service, ...] = DEFAULT_SERVICES
) -> int:
    """Insert the services that are not registered yet. Returns how many were created."""
    existing = {service.name for service in repository.list_all()}
    missing = [service for service in services if service.name not in existing]
    for service in missing:
        repository.add(service)
    return len(missing)


def run_seed(database: Database) -> int:
    with database.session_scope() as session:
        created = seed_services(SqlAlchemyServiceRepository(session))
    logger.info("seed finished", extra={"context": {"services_created": created}})
    return created


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    database = Database(settings.database_url)
    database.create_schema()
    run_seed(database)
    database.dispose()


if __name__ == "__main__":
    main()
