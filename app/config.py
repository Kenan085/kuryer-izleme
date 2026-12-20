"""Tətbiqin parametrləri. Hamısı mühit dəyişənlərindən (environment variables) oxunur."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    log_level: str
    max_active_orders_per_courier: int
    max_delivery_attempts: int
    app_version: str


def load_settings() -> Settings:
    return Settings(
        database_url=os.getenv(
            "DATABASE_URL", "postgresql+psycopg://app:app@localhost:5432/kuryer"
        ),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        max_active_orders_per_courier=int(os.getenv("MAX_ACTIVE_ORDERS_PER_COURIER", "3")),
        max_delivery_attempts=int(os.getenv("MAX_DELIVERY_ATTEMPTS", "3")),
        app_version=os.getenv("APP_VERSION", "1.0.0"),
    )


settings = load_settings()
