"""Shared fixtures: an isolated app per test (in-memory SQLite) with a frozen clock."""

from collections.abc import Iterator
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agendafacil.core.clock import FixedClock
from agendafacil.core.config import Settings
from agendafacil.main import create_app

TZ = ZoneInfo("America/Sao_Paulo")
FIXED_NOW = datetime(2026, 1, 15, 9, 0, tzinfo=TZ)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url="sqlite:///:memory:",
        log_level="WARNING",
        timezone="America/Sao_Paulo",
    )


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock(FIXED_NOW)


@pytest.fixture
def app(settings: Settings, clock: FixedClock) -> FastAPI:
    return create_app(settings, clock=clock)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
