import json
import logging
from datetime import datetime, time, timedelta

import pytest
from pydantic import ValidationError

from agendafacil.core.clock import FixedClock, SystemClock
from agendafacil.core.config import Settings
from agendafacil.core.errors import status_for
from agendafacil.core.logging import JsonFormatter, RequestIdFilter, request_id_ctx
from agendafacil.domain.exceptions import (
    AgendaFacilError,
    AppointmentAlreadyCancelled,
    AppointmentNotFound,
    PastDateNotAllowed,
    PersistenceError,
    ServiceNotFound,
    SlotUnavailable,
)
from tests.conftest import FIXED_NOW, TZ


class TestClock:
    def test_system_clock_is_timezone_aware(self) -> None:
        assert SystemClock(TZ).now().tzinfo == TZ

    def test_fixed_clock_returns_frozen_time_and_can_advance(self) -> None:
        clock = FixedClock(FIXED_NOW)
        assert clock.now() == FIXED_NOW
        clock.advance(timedelta(hours=1))
        assert clock.now() == FIXED_NOW + timedelta(hours=1)
        clock.set(FIXED_NOW)
        assert clock.now() == FIXED_NOW

    @pytest.mark.parametrize("method", ["init", "set"])
    def test_fixed_clock_rejects_naive_datetime(self, method: str) -> None:
        naive = datetime(2026, 1, 1, 10, 0)
        with pytest.raises(ValueError, match="timezone-aware"):
            FixedClock(naive) if method == "init" else FixedClock(FIXED_NOW).set(naive)


class TestSettings:
    def test_defaults(self) -> None:
        settings = Settings(_env_file=None)  # type: ignore[call-arg]
        assert settings.business_open == time(8, 0)
        assert settings.business_close == time(18, 0)
        assert settings.slot_minutes == 30
        assert str(settings.tz) == "America/Sao_Paulo"

    def test_reads_environment(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AGENDAFACIL_SLOT_MINUTES", "15")
        assert Settings(_env_file=None).slot_minutes == 15  # type: ignore[call-arg]

    def test_rejects_inverted_business_hours(self) -> None:
        with pytest.raises(ValidationError):
            Settings(_env_file=None, business_open=time(18), business_close=time(8))  # type: ignore[call-arg]


class TestErrorMapping:
    @pytest.mark.parametrize(
        ("error", "expected"),
        [
            (ServiceNotFound(1), 404),
            (AppointmentNotFound(1), 404),
            (SlotUnavailable(FIXED_NOW, FIXED_NOW + timedelta(minutes=30)), 409),
            (AppointmentAlreadyCancelled(1), 409),
            (PastDateNotAllowed(FIXED_NOW), 422),
            (PersistenceError(), 503),
            (AgendaFacilError(), 500),
        ],
    )
    def test_status_for(self, error: AgendaFacilError, expected: int) -> None:
        assert status_for(error) == expected

    def test_error_codes_are_stable(self) -> None:
        assert SlotUnavailable.code == "SLOT_UNAVAILABLE"
        assert PersistenceError().message.startswith("Falha ao acessar o banco")


class TestJsonLogging:
    def test_record_contains_request_id_and_context(self) -> None:
        token = request_id_ctx.set("abc123")
        try:
            record = logging.LogRecord("agendafacil.x", logging.INFO, __file__, 1, "hi", None, None)
            record.context = {"path": "/health"}
            RequestIdFilter().filter(record)
            payload = json.loads(JsonFormatter().format(record))
        finally:
            request_id_ctx.reset(token)
        assert payload["request_id"] == "abc123"
        assert payload["message"] == "hi"
        assert payload["path"] == "/health"
