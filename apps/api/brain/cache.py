"""
Colony.OS — AI Cache Layer
Reduces LLM COGS by 40-60% by memoizing expensive pilot & worker responses.
Uses Redis for distributed, TTL-based storage.
"""
import hashlib
import json
from typing import Optional, Any
import redis.asyncio as aioredis
from loguru import logger
from core.config import settings

class AICache:
    def __init__(self):
        self.url = settings.REDIS_URL
        self.ttl = 86400  # 24 hours default cache life
        self._redis: Optional[aioredis.Redis] = None

    async def get_redis(self) -> aioredis.Redis:
        """Ensures Redis connection is established and returns the client."""
        if self._redis is None:
            self._redis = aioredis.from_url(self.url, decode_responses=False)
        return self._redis

    def _generate_key(self, prompt: str, model: str, provider: str, params: dict) -> str:
        """Creates a unique hash for the request configuration."""
        params_str = json.dumps(params, sort_keys=True)
        raw = f"{provider}:{model}:{prompt}:{params_str}"
        return f"ai_cache:{hashlib.sha256(raw.encode()).hexdigest()}"

    async def get(self, prompt: str, model: str, provider: str, params: dict) -> Optional[str]:
        """Retrieves cached response if it exists."""
        try:
            r = await self.get_redis()
            key = self._generate_key(prompt, model, provider, params)
            cached = await r.get(key)
            if cached:
                logger.info(f"[CACHE] Hit! Saved tokens for {model}")
                return cached.decode('utf-8')
        except Exception as e:
            logger.error(f"[CACHE] Get error: {e}")
        return None

    async def set(self, prompt: str, model: str, provider: str, params: dict, response: str):
        """Stores response in cache."""
        try:
            r = await self.get_redis()
            key = self._generate_key(prompt, model, provider, params)
            await r.setex(key, self.ttl, response)
            logger.info(f"[CACHE] Stored result for {model}")
        except Exception as e:
            logger.error(f"[CACHE] Set error: {e}")

ai_cache = AICache()
