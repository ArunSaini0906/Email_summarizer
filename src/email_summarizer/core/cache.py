"""Optional Redis cache abstraction."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

try:
    import redis.asyncio as redis
except ImportError:  # pragma: no cover - optional dependency in local test environments
    redis = None


@dataclass
class CacheEntry:
    key: str
    value: dict


class SummaryCache:
    """Async cache for request deduplication and summary reuse."""

    def __init__(self, redis_url: str | None, ttl_seconds: int) -> None:
        self._ttl_seconds = ttl_seconds
        self._client = redis.from_url(redis_url, encoding="utf-8", decode_responses=True) if redis_url and redis else None

    @staticmethod
    def make_key(text: str, model_name: str) -> str:
        digest = hashlib.sha256(f"{model_name}:{text}".encode("utf-8")).hexdigest()
        return f"email-summary:{digest}"

    async def get(self, key: str) -> dict | None:
        if not self._client:
            return None
        try:
            payload = await self._client.get(key)
        except Exception:  # pragma: no cover - Redis is optional in local development
            self._client = None
            return None
        return json.loads(payload) if payload else None

    async def set(self, key: str, value: dict) -> None:
        if not self._client:
            return
        try:
            await self._client.set(key, json.dumps(value), ex=self._ttl_seconds)
        except Exception:  # pragma: no cover - Redis is optional in local development
            self._client = None
