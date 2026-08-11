from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from threading import Lock

from fastapi import Request

from app.domain.exceptions import ValidationException


@dataclass(frozen=True, slots=True)
class RateLimitRule:
    limit: int
    window_seconds: int


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._requests: dict[str, deque[datetime]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, rule: RateLimitRule) -> None:
        now = datetime.now(UTC)
        window_start = now - timedelta(seconds=rule.window_seconds)
        with self._lock:
            entries = self._requests[key]
            while entries and entries[0] <= window_start:
                entries.popleft()
            if len(entries) >= rule.limit:
                raise ValidationException("Too many requests")
            entries.append(now)


rate_limiter = InMemoryRateLimiter()


def rate_limit(rule: RateLimitRule):
    async def dependency(request: Request) -> None:
        forwarded_for = request.headers.get("x-forwarded-for")
        ip_address = forwarded_for.split(",")[0].strip() if forwarded_for else None
        client_key = ip_address or (request.client.host if request.client else "unknown")
        rate_limiter.check(f"{request.url.path}:{client_key}", rule)

    return dependency
