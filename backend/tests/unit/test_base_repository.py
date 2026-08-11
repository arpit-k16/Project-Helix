from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.repositories.base import BaseRepository, Pagination, RepositoryPage


class DummyEntity:
    id = SimpleNamespace(in_=lambda _: True)
    created_at = SimpleNamespace(desc=lambda: "created_desc", asc=lambda: "created_asc")
    deleted_at = SimpleNamespace(is_=lambda _: True)
    name = SimpleNamespace(in_=lambda _: True, is_=lambda _: True)

    def __init__(self, name: str = "Acme") -> None:
        self.id = uuid4()
        self.name = name
        self.deleted_at: datetime | None = None


@pytest.mark.asyncio
async def test_create_adds_flushes_and_refreshes_entity() -> None:
    session = SimpleNamespace(add=Mock(), flush=AsyncMock(), refresh=AsyncMock())
    repository: BaseRepository[Any] = BaseRepository(cast(Any, session), cast(Any, DummyEntity))

    entity = await repository.create({"name": "HELIX"})

    assert isinstance(entity, DummyEntity)
    assert entity.name == "HELIX"
    session.add.assert_called_once_with(entity)
    session.flush.assert_awaited_once()
    session.refresh.assert_awaited_once_with(entity)


@pytest.mark.asyncio
async def test_update_returns_none_when_entity_missing() -> None:
    repository: BaseRepository[Any] = BaseRepository(cast(Any, SimpleNamespace()), cast(Any, DummyEntity))
    repository.get_by_id = AsyncMock(return_value=None)  # type: ignore[method-assign]

    assert await repository.update(uuid4(), {"name": "New"}) is None


def test_pagination_validates_bounds() -> None:
    assert RepositoryPage(items=[DummyEntity()], total=2, limit=1, offset=0).has_next

    with pytest.raises(ValueError):
        Pagination(limit=0)

    with pytest.raises(ValueError):
        Pagination(offset=-1)
