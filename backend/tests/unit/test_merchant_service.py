from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.domain.exceptions import MerchantNotFound
from app.models.merchant import BusinessSize
from app.schemas.cbm import MerchantCreate
from app.services.merchant import MerchantService


def merchant_entity() -> SimpleNamespace:
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=uuid4(),
        workspace_id=uuid4(),
        business_name="HELIX Labs",
        industry="software",
        country="US",
        currency="USD",
        business_size=BusinessSize.SMALL,
        created_at=now,
        updated_at=now,
    )


@pytest.mark.asyncio
async def test_create_merchant_commits_and_returns_read_model() -> None:
    repository = SimpleNamespace(create=AsyncMock(return_value=merchant_entity()))
    transaction_manager = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    service = MerchantService(cast(Any, repository), cast(Any, transaction_manager))

    result = await service.create_merchant(
        MerchantCreate(
            business_name="HELIX Labs",
            industry="software",
            country="us",
            currency="usd",
            business_size=BusinessSize.SMALL,
        ),
        workspace_id=uuid4(),
    )

    assert result.country == "US"
    assert result.currency == "USD"
    repository.create.assert_awaited_once()
    transaction_manager.commit.assert_awaited_once()
    transaction_manager.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_merchant_raises_not_found() -> None:
    repository = SimpleNamespace(get_by_id=AsyncMock(return_value=None))
    service = MerchantService(
        cast(Any, repository),
        cast(Any, SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())),
    )

    with pytest.raises(MerchantNotFound):
        await service.get_merchant(uuid4())
