"""Distributed rate limiting utilities."""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Protocol

from fastapi import HTTPException, Request, status

try:
    import redis.asyncio as redis
except ImportError:  # pragma: no cover - optional dependency for local tests
    redis = None

from email_summarizer.core.config import Settings


class RateLimitStore(Protocol):
    """Storage contract for distributed rate limit counters."""

    async def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        ...


@dataclass
class InMemorySlidingWindowStore:
    """Fallback sliding window store for single-process deployments."""

    ttl_seconds: int

    def __post_init__(self) -> None:
        self._events: dict[str, list[float]] = {}

    async def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.monotonic()
        window_start = now - window_seconds
        timestamps = [stamp for stamp in self._events.get(key, []) if stamp >= window_start]
        if len(timestamps) >= limit:
            self._events[key] = timestamps
            return False
        timestamps.append(now)
        self._events[key] = timestamps
        return True


class RedisSlidingWindowStore:
    """Redis-backed rate limiter for multi-instance deployments."""

    def __init__(self, redis_url: str) -> None:
        if redis is None:  # pragma: no cover - optional dependency for local tests
            raise RuntimeError("redis package is required for RedisSlidingWindowStore")
        self._client = redis.from_url(redis_url, decode_responses=True)

    async def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.time()
        window_start = now - window_seconds
        try:
            async with self._client.pipeline(transaction=True) as pipe:
                await pipe.zremrangebyscore(key, 0, window_start)
                await pipe.zcard(key)
                _, count = await pipe.execute()
                if count >= limit:
                    return False
                member = hashlib.sha256(f"{key}:{now}".encode("utf-8")).hexdigest()
                await self._client.zadd(key, {member: now})
                await self._client.expire(key, window_seconds)
                return True
        except Exception:  # pragma: no cover - Redis is optional in local development
            return True


def build_rate_limit_store(settings: Settings) -> RateLimitStore:
    """Choose Redis when configured, otherwise fall back to memory."""

    if settings.redis_url:
        try:
            store = RedisSlidingWindowStore(settings.redis_url)
            return store
        except RuntimeError:
            pass
    return InMemorySlidingWindowStore(ttl_seconds=settings.cache_ttl_seconds or 3600)


def rate_limit_key(request: Request) -> str:
    """Build a stable request key from client and route data."""

    client_host = request.headers.get("x-forwarded-for", request.client.host if request.client else "anonymous")
    route = request.url.path
    return f"rate-limit:{client_host}:{route}"


async def enforce_rate_limit(request: Request, settings: Settings, store: RateLimitStore) -> None:
    """Raise a 429 response when the request budget is exceeded."""

    limit = max(1, settings.rate_limit_requests_per_minute)
    allowed = await store.allow(rate_limit_key(request), limit=limit, window_seconds=settings.rate_limit_window_seconds)
    if not allowed:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
