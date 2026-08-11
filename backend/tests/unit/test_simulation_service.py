from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.domain.exceptions import SimulationNotFound
from app.schemas.cbm import SimulationUpdate
from app.services.simulation import SimulationService


def simulation_entity(merchant_id: UUID) -> SimpleNamespace:
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=uuid4(),
        merchant_id=merchant_id,
        scenario={"pricing": "increase"},
        genome_before={"fitness": 0.6},
        genome_after={"fitness": 0.7},
        confidence=Decimal("0.80"),
        created_at=now,
        updated_at=now,
    )


@pytest.mark.asyncio
async def test_store_results_updates_existing_simulation() -> None:
    merchant_id = uuid4()
    repository = SimpleNamespace(update=AsyncMock(return_value=simulation_entity(merchant_id)))
    transaction_manager = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    service = SimulationService(
        simulations=cast(Any, repository),
        merchants=cast(Any, SimpleNamespace()),
        transaction_manager=cast(Any, transaction_manager),
    )

    result = await service.store_results(
        uuid4(),
        SimulationUpdate(genome_after={"fitness": 0.7}, confidence=Decimal("0.80")),
    )

    assert result.confidence == Decimal("0.80")
    repository.update.assert_awaited_once()
    transaction_manager.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_simulation_raises_not_found() -> None:
    service = SimulationService(
        simulations=cast(Any, SimpleNamespace(get_by_id=AsyncMock(return_value=None))),
        merchants=cast(Any, SimpleNamespace()),
        transaction_manager=cast(Any, SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())),
    )

    with pytest.raises(SimulationNotFound):
        await service.get_simulation(uuid4())
