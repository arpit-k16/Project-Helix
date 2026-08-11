from __future__ import annotations

from typing import Any, cast
from unittest.mock import AsyncMock

import pytest

from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository


@pytest.mark.asyncio
async def test_list_by_country_normalizes_country_code() -> None:
    repository = MerchantRepository(cast(Any, AsyncMock()))
    repository.filter = AsyncMock(return_value=[])  # type: ignore[method-assign]

    await repository.list_by_country("in", Pagination(limit=10))

    repository.filter.assert_awaited_once_with({"country": "IN"}, pagination=Pagination(limit=10))
