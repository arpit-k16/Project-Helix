from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("HELIX_ENVIRONMENT", "testing")
os.environ.setdefault("HELIX_JWT_SECRET_KEY", "test-secret-key-with-at-least-32-characters")

from app.main import create_app  # noqa: E402


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with TestClient(create_app()) as test_client:
        yield test_client
