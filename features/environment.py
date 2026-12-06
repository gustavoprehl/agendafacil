"""behave hooks: each scenario gets its own app, in-memory database and frozen clock."""

from datetime import datetime
from zoneinfo import ZoneInfo

from behave.model import Scenario
from behave.runner import Context
from fastapi.testclient import TestClient

from agendafacil.core.clock import FixedClock
from agendafacil.core.config import Settings
from agendafacil.main import create_app

TZ = ZoneInfo("America/Sao_Paulo")
# Thursday 15/01/2026 09:00 local time – "now" in every scenario unless a step changes it.
DEFAULT_NOW = datetime(2026, 1, 15, 9, 0, tzinfo=TZ)


def before_scenario(context: Context, scenario: Scenario) -> None:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url="sqlite:///:memory:",
        log_level="WARNING",
        timezone="America/Sao_Paulo",
    )
    context.tz = TZ
    context.clock = FixedClock(DEFAULT_NOW)
    context.app = create_app(settings, clock=context.clock)
    context.client = TestClient(context.app)
    context.client.__enter__()  # runs the lifespan (schema + seed)
    context.response = None


def after_scenario(context: Context, scenario: Scenario) -> None:
    context.client.__exit__(None, None, None)
