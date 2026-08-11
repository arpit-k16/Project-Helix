from __future__ import annotations

import json
from enum import StrEnum
from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Environment(StrEnum):
    LOCAL = "local"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    app_name: str = "HELIX API"
    description: str = "Backend API for the HELIX Business Genome Intelligence Platform"
    version: str = "0.1.0"
    environment: Environment = Environment.LOCAL
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    backend_cors_origins: list[str] = Field(default_factory=list)

    database_url_override: str | None = Field(default=None, alias="DATABASE_URL")
    database_url_env: str | None = Field(default=None, alias="HELIX_DATABASE_URL")
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "helix"
    postgres_password: str = "helix_dev_password"
    postgres_db: str = "helix"

    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "change-this-development-secret-key-before-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_minutes: int = 60 * 24 * 7
    password_reset_token_expire_minutes: int = 30

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_prefix="HELIX_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if value is None or value == "":
            return []
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                return [origin.strip() for origin in value.split(",") if origin.strip()]
            if isinstance(parsed, list):
                return [str(origin) for origin in parsed]
        if isinstance(value, list):
            return [str(origin) for origin in value]
        raise TypeError("CORS origins must be a JSON array or comma-separated string")

    @model_validator(mode="after")
    def validate_production_settings(self) -> Settings:
        default_secret = "change-this-development-secret-key-before-production"
        if self.environment is Environment.PRODUCTION and self.jwt_secret_key == default_secret:
            raise ValueError("HELIX_JWT_SECRET_KEY must be changed in production")
        if self.access_token_expire_minutes <= 0 or self.refresh_token_expire_minutes <= 0:
            raise ValueError("Token expiration values must be positive")
        return self

    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override
        if self.database_url_env:
            return self.database_url_env
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        ).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
