from __future__ import annotations

from collections.abc import AsyncGenerator, Generator

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.db.session import get_async_session, get_session


def get_db() -> Generator[Session, None, None]:
    yield from get_session()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_async_session():
        yield session
