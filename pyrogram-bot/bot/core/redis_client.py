"""
redis_client.py

Redis client wrapper with automatic fallback to in-memory cache.

If Redis is not available (or REDIS_ENABLED=false), all operations
fall back to an in-memory dict-based cache. This ensures the bot
works in all environments without requiring Redis.

SOLID:
- Single Responsibility: only manages Redis connections
- Open/Closed: fallback strategy can be swapped
"""

import asyncio
import json
import time
from typing import Any, Optional, Union

from bot.core.config import settings
from bot.core.logger import logger


class InMemoryCache:
    """
    Simple in-memory cache with TTL support.

    Used as a fallback when Redis is not available.
    Thread-safe for async usage (single-threaded event loop).
    """

    def __init__(self) -> None:
        self._data: dict[str, tuple[Any, Optional[float]]] = {}
        # key → (value, expiry_timestamp or None)
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> Optional[str]:
        """Get a value by key. Returns None if not found or expired."""
        async with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None

            value, expiry = entry
            if expiry is not None and time.time() >= expiry:
                # Expired
                del self._data[key]
                return None

            return value

    async def set(self, key: str, value: str, ttl: Optional[int] = None) -> None:
        """Set a value with optional TTL (seconds)."""
        async with self._lock:
            expiry = time.time() + ttl if ttl is not None else None
            self._data[key] = (value, expiry)

    async def delete(self, key: str) -> bool:
        """Delete a key. Returns True if the key existed."""
        async with self._lock:
            if key in self._data:
                del self._data[key]
                return True
            return False

    async def exists(self, key: str) -> bool:
        """Check if a key exists and is not expired."""
        value = await self.get(key)
        return value is not None

    async def expire(self, key: str, ttl: int) -> bool:
        """Set TTL on an existing key."""
        async with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return False
            value, _ = entry
            self._data[key] = (value, time.time() + ttl)
            return True

    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment a value (for rate limiting)."""
        async with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self._data[key] = (str(amount), None)
                return amount

            current = int(entry[0]) if entry[0] else 0
            new_value = current + amount
            self._data[key] = (str(new_value), entry[1])
            return new_value

    async def cleanup_expired(self) -> int:
        """Remove all expired entries. Returns count of removed entries."""
        async with self._lock:
            now = time.time()
            expired = [
                key for key, (_, expiry) in self._data.items()
                if expiry is not None and now >= expiry
            ]
            for key in expired:
                del self._data[key]
            return len(expired)

    async def flush(self) -> None:
        """Clear all cached data."""
        async with self._lock:
            self._data.clear()

    def size(self) -> int:
        """Get the number of cached entries."""
        return len(self._data)


class RedisClient:
    """
    Redis client with automatic fallback to in-memory cache.

    Usage:
        client = RedisClient()
        await client.connect()

        await client.set('key', 'value', ttl=60)
        value = await client.get('key')
        await client.delete('key')
    """

    def __init__(self) -> None:
        self._redis = None
        self._fallback = InMemoryCache()
        self._connected = False
        self._using_redis = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def is_using_redis(self) -> bool:
        """True if using real Redis, False if using in-memory fallback."""
        return self._using_redis

    async def connect(self) -> None:
        """Connect to Redis if enabled, otherwise use in-memory fallback."""
        if not settings.REDIS_ENABLED or not settings.REDIS_URL:
            logger.info('Redis disabled, using in-memory cache')
            self._connected = True
            self._using_redis = False
            return

        try:
            import redis.asyncio as aioredis

            self._redis = aioredis.from_url(
                settings.REDIS_URL,
                encoding='utf-8',
                decode_responses=True,
                max_connections=20,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True,
            )

            # Test the connection
            await self._redis.ping()
            self._connected = True
            self._using_redis = True
            logger.info('Redis connected', url=settings.REDIS_URL)

        except Exception as e:
            logger.warning(
                'Redis connection failed, falling back to in-memory cache',
                error=str(e),
            )
            self._redis = None
            self._connected = True
            self._using_redis = False

    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self._redis:
            try:
                await self._redis.close()
                logger.info('Redis disconnected')
            except Exception as e:
                logger.warning('Error disconnecting Redis', error=str(e))
            self._redis = None

        await self._fallback.flush()
        self._connected = False

    # ========================================
    # Cache operations (with fallback)
    # ========================================

    async def get(self, key: str) -> Optional[str]:
        """Get a value by key."""
        if self._using_redis and self._redis:
            try:
                return await self._redis.get(key)
            except Exception as e:
                logger.warning('Redis get failed, using fallback', error=str(e))
                return await self._fallback.get(key)
        return await self._fallback.get(key)

    async def set(self, key: str, value: str, ttl: Optional[int] = None) -> None:
        """Set a value with optional TTL (seconds)."""
        if self._using_redis and self._redis:
            try:
                if ttl:
                    await self._redis.setex(key, ttl, value)
                else:
                    await self._redis.set(key, value)
                return
            except Exception as e:
                logger.warning('Redis set failed, using fallback', error=str(e))

        await self._fallback.set(key, value, ttl)

    async def delete(self, key: str) -> bool:
        """Delete a key."""
        if self._using_redis and self._redis:
            try:
                result = await self._redis.delete(key)
                return result > 0
            except Exception as e:
                logger.warning('Redis delete failed, using fallback', error=str(e))

        return await self._fallback.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if a key exists."""
        if self._using_redis and self._redis:
            try:
                result = await self._redis.exists(key)
                return result > 0
            except Exception as e:
                logger.warning('Redis exists failed, using fallback', error=str(e))

        return await self._fallback.exists(key)

    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment a counter (for rate limiting)."""
        if self._using_redis and self._redis:
            try:
                return await self._redis.incrby(key, amount)
            except Exception as e:
                logger.warning('Redis incr failed, using fallback', error=str(e))

        return await self._fallback.incr(key, amount)

    async def expire(self, key: str, ttl: int) -> bool:
        """Set TTL on an existing key."""
        if self._using_redis and self._redis:
            try:
                return await self._redis.expire(key, ttl)
            except Exception as e:
                logger.warning('Redis expire failed, using fallback', error=str(e))

        return await self._fallback.expire(key, ttl)

    # ========================================
    # JSON helpers
    # ========================================

    async def get_json(self, key: str) -> Optional[Any]:
        """Get and parse a JSON value."""
        value = await self.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return None

    async def set_json(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Serialize and set a JSON value."""
        json_str = json.dumps(value, ensure_ascii=False, default=str)
        await self.set(key, json_str, ttl)

    # ========================================
    # Maintenance
    # ========================================

    async def cleanup_expired(self) -> int:
        """Remove expired entries (only works for in-memory fallback)."""
        if not self._using_redis:
            return await self._fallback.cleanup_expired()
        return 0  # Redis handles expiration automatically

    def get_stats(self) -> dict:
        """Get cache statistics."""
        if self._using_redis:
            return {
                'type': 'redis',
                'connected': self._connected,
            }
        return {
            'type': 'in_memory',
            'connected': self._connected,
            'size': self._fallback.size(),
        }


# ============================================
# Singleton instance
# ============================================

_redis_client: Optional[RedisClient] = None


def get_redis_client() -> RedisClient:
    """Get the singleton RedisClient instance."""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client


async def init_redis() -> None:
    """Initialize the Redis client. Call at startup."""
    client = get_redis_client()
    await client.connect()


async def close_redis() -> None:
    """Disconnect the Redis client. Call at shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.disconnect()
        _redis_client = None
