from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TypeVar

from pydantic import BaseModel

from app.db.transactions import AsyncTransactionManager

ResultT = TypeVar("ResultT")


class ApplicationService:
    def __init__(self, transaction_manager: AsyncTransactionManager) -> None:
        self.transaction_manager = transaction_manager

    async def _write(self, operation: Callable[[], Awaitable[ResultT]]) -> ResultT:
        try:
            result = await operation()
            await self.transaction_manager.commit()
            return result
        except Exception:
            await self.transaction_manager.rollback()
            raise


def to_read_model(schema: type[ResultT], entity: object) -> ResultT:
    if issubclass(schema, BaseModel):
        return schema.model_validate(entity)  # type: ignore[return-value]
    raise TypeError("schema must be a Pydantic model")
