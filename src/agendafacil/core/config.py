"""Application settings, loaded from environment variables (prefix ``AGENDAFACIL_``)."""

from datetime import time
from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AGENDAFACIL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AgendaFácil"
    environment: str = "dev"
    log_level: str = "INFO"

    database_url: str = "sqlite:///./agendafacil.db"
    database_echo: bool = False
    seed_on_startup: bool = True

    timezone: str = "America/Sao_Paulo"
    business_open: time = time(8, 0)
    business_close: time = time(18, 0)
    slot_minutes: int = Field(default=30, gt=0, le=240)

    @model_validator(mode="after")
    def _check_business_hours(self) -> "Settings":
        if self.business_open >= self.business_close:
            raise ValueError("business_open must be earlier than business_close")
        ZoneInfo(self.timezone)  # fail fast on an invalid timezone name
        return self

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


@lru_cache
def get_settings() -> Settings:
    return Settings()
