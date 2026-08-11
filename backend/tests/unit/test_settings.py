from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Environment, Settings


def test_settings_builds_database_url_from_components() -> None:
    settings = Settings(
        postgres_user="user",
        postgres_password="password",
        postgres_host="db",
        postgres_port=5432,
        postgres_db="helix",
    )

    assert settings.database_url == "postgresql+psycopg://user:password@db:5432/helix"


def test_settings_rejects_default_secret_in_production() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment=Environment.PRODUCTION,
            jwt_secret_key="change-this-development-secret-key-before-production",
        )
