"""App factory. Run with: ``uvicorn agendafacil.main:create_app --factory``."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from agendafacil import __version__
from agendafacil.api.routes import appointments, health, services
from agendafacil.core.clock import Clock, SystemClock
from agendafacil.core.config import Settings, get_settings
from agendafacil.core.database import Database
from agendafacil.core.errors import register_exception_handlers
from agendafacil.core.logging import configure_logging, register_request_logging
from agendafacil.seed import run_seed


def create_app(
    settings: Settings | None = None,
    *,
    clock: Clock | None = None,
    database: Database | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    database = database or Database(settings.database_url, echo=settings.database_echo)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        database.create_schema()
        if settings.seed_on_startup:
            run_seed(database)
        yield
        database.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="API REST de agendamento de serviços – trabalho de Teste de Software.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.database = database
    app.state.clock = clock or SystemClock(settings.tz)

    register_request_logging(app)
    register_exception_handlers(app)
    app.include_router(health.router)
    app.include_router(services.router)
    app.include_router(appointments.router)
    return app
