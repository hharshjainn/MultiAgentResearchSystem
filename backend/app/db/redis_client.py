"""
Redis client - async operations for caching, queues, and session management
"""
import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

redis_client: Optional[aioredis.Redis] = None


async def init_redis():
    global redis_client
    redis_client = aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
        max_connections=20,
    )
    await redis_client.ping()
    logger.info("Redis connection established")


async def close_redis():
    global redis_client
    if redis_client:
        await redis_client.aclose()


def get_redis() -> aioredis.Redis:
    if redis_client is None:
        raise RuntimeError("Redis not initialized")
    return redis_client


class RedisCache:
    """High-level Redis cache operations."""

    def __init__(self, client: aioredis.Redis):
        self.client = client

    async def get(self, key: str) -> Optional[Any]:
        value = await self.client.get(key)
        if value:
            return json.loads(value)
        return None

    async def set(self, key: str, value: Any, ttl: int = settings.REDIS_CACHE_TTL):
        await self.client.setex(key, ttl, json.dumps(value, default=str))

    async def delete(self, key: str):
        await self.client.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self.client.exists(key))

    async def get_session(self, session_id: str) -> Optional[dict]:
        return await self.get(f"session:{session_id}")

    async def set_session(self, session_id: str, data: dict, ttl: int = 86400):
        await self.set(f"session:{session_id}", data, ttl)

    async def get_search_cache(self, query_hash: str) -> Optional[list]:
        return await self.get(f"search:{query_hash}")

    async def set_search_cache(self, query_hash: str, results: list):
        await self.set(f"search:{query_hash}", results, settings.REDIS_SEARCH_CACHE_TTL)

    async def get_agent_state(self, research_id: str) -> Optional[dict]:
        return await self.get(f"agent_state:{research_id}")

    async def set_agent_state(self, research_id: str, state: dict, ttl: int = 7200):
        await self.set(f"agent_state:{research_id}", state, ttl)

    async def publish_progress(self, research_id: str, event: dict):
        await self.client.publish(f"progress:{research_id}", json.dumps(event, default=str))

    async def update_progress(self, research_id: str, agent: str, status: str,
                               message: str = "", progress: int = 0):
        event = {
            "agent": agent,
            "status": status,
            "message": message,
            "progress": progress,
        }
        await self.publish_progress(research_id, event)
        # Also store latest state
        await self.set(
            f"progress_state:{research_id}",
            event,
            ttl=7200
        )

    async def lpush_task(self, queue: str, task: dict):
        await self.client.lpush(queue, json.dumps(task))

    async def brpop_task(self, queue: str, timeout: int = 0) -> Optional[dict]:
        result = await self.client.brpop(queue, timeout=timeout)
        if result:
            _, value = result
            return json.loads(value)
        return None


async def get_cache() -> RedisCache:
    return RedisCache(get_redis())
