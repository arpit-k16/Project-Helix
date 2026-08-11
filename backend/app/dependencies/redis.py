from __future__ import annotations

from collections.abc import AsyncGenerator

from redis.asyncio import Redis

from app.db.redis import get_redis_client


async def get_redis() -> AsyncGenerator[Redis, None]:
    yield get_redis_client()
