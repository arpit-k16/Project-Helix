from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession


class AsyncTransactionManager:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[AsyncSession]:
        try:
            yield self.session
            await self.commit()
        except Exception:
            await self.rollback()
            raise

    @asynccontextmanager
    async def nested(self) -> AsyncIterator[AsyncSession]:
        async with self.session.begin_nested():
            yield self.session
