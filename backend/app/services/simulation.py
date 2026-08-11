from __future__ import annotations

from uuid import UUID

from app.db.transactions import AsyncTransactionManager
from app.domain.exceptions import MerchantNotFound, SimulationNotFound
from app.repositories.base import Pagination
from app.repositories.merchant import MerchantRepository
from app.repositories.simulation import SimulationRepository
from app.schemas.cbm import SimulationCreate, SimulationRead, SimulationUpdate
from app.services.base import ApplicationService, to_read_model


class SimulationService(ApplicationService):
    def __init__(
        self,
        simulations: SimulationRepository,
        merchants: MerchantRepository,
        transaction_manager: AsyncTransactionManager,
    ) -> None:
        super().__init__(transaction_manager)
        self.simulations = simulations
        self.merchants = merchants

    async def create_simulation(self, payload: SimulationCreate, *, workspace_id: UUID) -> SimulationRead:
        async def operation() -> SimulationRead:
            if await self.merchants.get_by_id_for_workspace(payload.merchant_id, workspace_id) is None:
                raise MerchantNotFound("Merchant was not found")
            data = payload.model_dump()
            data["workspace_id"] = workspace_id
            entity = await self.simulations.create(data)
            return to_read_model(SimulationRead, entity)

        return await self._write(operation)

    async def list_simulations(
        self,
        merchant_id: UUID,
        pagination: Pagination | None = None,
    ) -> list[SimulationRead]:
        entities = await self.simulations.list_by_merchant(merchant_id, pagination)
        return [to_read_model(SimulationRead, entity) for entity in entities]

    async def get_simulation(self, simulation_id: UUID) -> SimulationRead:
        entity = await self.simulations.get_by_id(simulation_id)
        if entity is None:
            raise SimulationNotFound("Simulation was not found")
        return to_read_model(SimulationRead, entity)

    async def store_results(self, simulation_id: UUID, payload: SimulationUpdate) -> SimulationRead:
        async def operation() -> SimulationRead:
            entity = await self.simulations.update(simulation_id, payload.model_dump(exclude_unset=True))
            if entity is None:
                raise SimulationNotFound("Simulation was not found")
            return to_read_model(SimulationRead, entity)

        return await self._write(operation)
