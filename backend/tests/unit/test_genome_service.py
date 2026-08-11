from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.domain.exceptions import GenomeNotFound, MerchantNotFound
from app.schemas.cbm import MerchantGenomeCreate
from app.services.genome import GenomeService


def genome_entity(merchant_id: UUID, workspace_id: UUID | None = None) -> SimpleNamespace:
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=uuid4(),
        merchant_id=merchant_id,
        workspace_id=workspace_id or uuid4(),
        growth=Decimal("0.80"),
        cash_flow=Decimal("0.70"),
        customer=Decimal("0.60"),
        operations=Decimal("0.75"),
        risk=Decimal("0.20"),
        adaptability=Decimal("0.85"),
        fitness=Decimal("0.78"),
        confidence=Decimal("0.90"),
        genome_version="v1",
        generated_at=now,
        created_at=now,
        updated_at=now,
    )


@pytest.mark.asyncio
async def test_store_genome_requires_existing_merchant() -> None:
    merchant_id = uuid4()
    workspace_id = uuid4()
    service = GenomeService(
        genomes=cast(Any, SimpleNamespace(create=AsyncMock())),
        features=cast(Any, SimpleNamespace()),
        embeddings=cast(Any, SimpleNamespace()),
        merchants=cast(Any, SimpleNamespace(get_by_id=AsyncMock(return_value=None))),
        transaction_manager=cast(Any, SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())),
    )

    with pytest.raises(MerchantNotFound):
        await service.store_genome(
            MerchantGenomeCreate(
                merchant_id=merchant_id,
                growth=Decimal("0.1"),
                cash_flow=Decimal("0.1"),
                customer=Decimal("0.1"),
                operations=Decimal("0.1"),
                risk=Decimal("0.1"),
                adaptability=Decimal("0.1"),
                fitness=Decimal("0.1"),
                confidence=Decimal("0.1"),
                genome_version="v1",
            ),
            workspace_id=workspace_id,
        )


@pytest.mark.asyncio
async def test_get_latest_genome_returns_read_model() -> None:
    merchant_id = uuid4()
    service = GenomeService(
        genomes=cast(
            Any,
            SimpleNamespace(get_latest_for_merchant=AsyncMock(return_value=genome_entity(merchant_id))),
        ),
        features=cast(Any, SimpleNamespace()),
        embeddings=cast(Any, SimpleNamespace()),
        merchants=cast(Any, SimpleNamespace()),
        transaction_manager=cast(Any, SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())),
    )

    result = await service.get_latest_genome(merchant_id)

    assert result.merchant_id == merchant_id
    assert result.genome_version == "v1"


@pytest.mark.asyncio
async def test_get_latest_genome_raises_not_found() -> None:
    service = GenomeService(
        genomes=cast(Any, SimpleNamespace(get_latest_for_merchant=AsyncMock(return_value=None))),
        features=cast(Any, SimpleNamespace()),
        embeddings=cast(Any, SimpleNamespace()),
        merchants=cast(Any, SimpleNamespace()),
        transaction_manager=cast(Any, SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())),
    )

    with pytest.raises(GenomeNotFound):
        await service.get_latest_genome(uuid4())
