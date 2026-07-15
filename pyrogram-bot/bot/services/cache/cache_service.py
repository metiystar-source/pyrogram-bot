"""
cache_service.py

High-level cache service with namespace support and TTL management.

Provides typed caching for:
- Settings (TTL: 5 minutes)
- Permissions (TTL: 1 minute)
- User data (TTL: 2 minutes)
- Custom data (configurable TTL)

Uses RedisClient under the hood (Redis or in-memory fallback).

SOLID:
- Single Responsibility: only manages cache operations
- Dependency Inversion: depends on RedisClient abstraction
"""

import json
from typing import Any, Optional

from bot.core.config import settings
from bot.core.logger import logger
from bot.core.redis_client import get_redis_client


# ============================================
# Cache key prefixes (namespaces)
# ============================================

class CacheNamespace:
    """Cache key namespaces to avoid collisions."""

    SETTING = 'cache:setting'
    PERMISSION = 'cache:perm'
    USER = 'cache:user'
    USER_ROLE = 'cache:user_role'
    QUEUE_STATE = 'cache:queue'
    VC_STATE = 'cache:vc'
    STATS = 'cache:stats'
    RATE_LIMIT = 'rl'  # Rate limiting (shorter key)


class CacheService:
    """
    High-level cache service with namespace support.

    Usage:
        cache = CacheService()

        # Cache a setting
        await cache.set_setting('global:volume', 100)
        volume = await cache.get_setting('global:volume')

        # Cache a permission check
        await cache.set_permission(123, 'queue_add', True)
        has_perm = await cache.get_permission(123, 'queue_add')
    """

    def __init__(self) -> None:
        self._client = get_redis_client()

    @property
    def is_using_redis(self) -> bool:
        """Check if using Redis (vs in-memory)."""
        return self._client.is_using_redis

    # ========================================
    # Generic cache operations
    # ========================================

    async def get_raw(self, key: str) -> Optional[str]:
        """Get a raw string value."""
        return await self._client.get(key)

    async def set_raw(self, key: str, value: str, ttl: Optional[int] = None) -> None:
        """Set a raw string value."""
        await self._client.set(key, value, ttl)

    async def get_json(self, key: str) -> Optional[Any]:
        """Get and parse a JSON value."""
        return await self._client.get_json(key)

    async def set_json(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Serialize and set a JSON value."""
        await self._client.set_json(key, value, ttl)

    async def delete(self, key: str) -> bool:
        """Delete a key."""
        return await self._client.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if a key exists."""
        return await self._client.exists(key)

    # ========================================
    # Settings cache
    # ========================================

    async def get_setting(self, key: str) -> Optional[Any]:
        """Get a cached setting value."""
        cache_key = f'{CacheNamespace.SETTING}:{key}'
        return await self._client.get_json(cache_key)

    async def set_setting(self, key: str, value: Any) -> None:
        """Cache a setting value."""
        cache_key = f'{CacheNamespace.SETTING}:{key}'
        await self._client.set_json(cache_key, value, ttl=settings.CACHE_TTL_SETTINGS)

    async def invalidate_setting(self, key: str) -> None:
        """Invalidate a cached setting."""
        cache_key = f'{CacheNamespace.SETTING}:{key}'
        await self._client.delete(cache_key)

    async def invalidate_all_settings(self) -> None:
        """Invalidate all cached settings (when bulk update occurs)."""
        # For Redis, we'd use SCAN + DEL; for in-memory, we can't easily do this
        # The simplest approach is to wait for TTL expiration
        logger.info('Settings cache invalidation requested (will expire by TTL)')

    # ========================================
    # Permission cache
    # ========================================

    async def get_permission(self, user_id: int, permission: str) -> Optional[bool]:
        """Get a cached permission check result."""
        cache_key = f'{CacheNamespace.PERMISSION}:{user_id}:{permission}'
        value = await self._client.get(cache_key)
        if value is None:
            return None
        return value == 'true'

    async def set_permission(self, user_id: int, permission: str, has_perm: bool) -> None:
        """Cache a permission check result."""
        cache_key = f'{CacheNamespace.PERMISSION}:{user_id}:{permission}'
        await self._client.set(cache_key, 'true' if has_perm else 'false', ttl=settings.CACHE_TTL_PERMISSIONS)

    async def invalidate_user_permissions(self, user_id: int) -> None:
        """Invalidate all cached permissions for a user."""
        # For Redis, we'd use SCAN; for in-memory, we track keys
        # Simplest: invalidate the common permissions
        from bot.services.security.permissions import Permission
        for perm in Permission:
            cache_key = f'{CacheNamespace.PERMISSION}:{user_id}:{perm.value}'
            await self._client.delete(cache_key)

    # ========================================
    # User data cache
    # ========================================

    async def get_user(self, user_id: int) -> Optional[dict]:
        """Get cached user data."""
        cache_key = f'{CacheNamespace.USER}:{user_id}'
        return await self._client.get_json(cache_key)

    async def set_user(self, user_id: int, user_data: dict) -> None:
        """Cache user data."""
        cache_key = f'{CacheNamespace.USER}:{user_id}'
        await self._client.set_json(cache_key, user_data, ttl=settings.CACHE_TTL_USER)

    async def invalidate_user(self, user_id: int) -> None:
        """Invalidate cached user data."""
        cache_key = f'{CacheNamespace.USER}:{user_id}'
        await self._client.delete(cache_key)
        # Also invalidate permissions
        await self.invalidate_user_permissions(user_id)

    # ========================================
    # User role cache
    # ========================================

    async def get_user_role(self, user_id: int) -> Optional[str]:
        """Get cached user role."""
        cache_key = f'{CacheNamespace.USER_ROLE}:{user_id}'
        return await self._client.get(cache_key)

    async def set_user_role(self, user_id: int, role: str) -> None:
        """Cache user role."""
        cache_key = f'{CacheNamespace.USER_ROLE}:{user_id}'
        await self._client.set(cache_key, role, ttl=settings.CACHE_TTL_USER)

    async def invalidate_user_role(self, user_id: int) -> None:
        """Invalidate cached user role."""
        cache_key = f'{CacheNamespace.USER_ROLE}:{user_id}'
        await self._client.delete(cache_key)

    # ========================================
    # Rate limiting
    # ========================================

    async def check_rate_limit(
        self,
        user_id: int,
        limit: int,
        window: int,
    ) -> tuple[bool, int]:
        """
        Check rate limit for a user.

        Returns:
            (is_allowed, current_count)
        """
        cache_key = f'{CacheNamespace.RATE_LIMIT}:{user_id}'

        count = await self._client.incr(cache_key)
        if count == 1:
            # First request in window — set TTL
            await self._client.expire(cache_key, window)

        return count <= limit, count

    async def reset_rate_limit(self, user_id: int) -> None:
        """Reset rate limit for a user."""
        cache_key = f'{CacheNamespace.RATE_LIMIT}:{user_id}'
        await self._client.delete(cache_key)

    # ========================================
    # Queue state cache
    # ========================================

    async def get_queue_state(self, chat_id: int) -> Optional[dict]:
        """Get cached queue state."""
        cache_key = f'{CacheNamespace.QUEUE_STATE}:{chat_id}'
        return await self._client.get_json(cache_key)

    async def set_queue_state(self, chat_id: int, state: dict) -> None:
        """Cache queue state (short TTL for consistency)."""
        cache_key = f'{CacheNamespace.QUEUE_STATE}:{chat_id}'
        await self._client.set_json(cache_key, state, ttl=30)  # 30s

    async def invalidate_queue_state(self, chat_id: int) -> None:
        """Invalidate cached queue state."""
        cache_key = f'{CacheNamespace.QUEUE_STATE}:{chat_id}'
        await self._client.delete(cache_key)

    # ========================================
    # Stats cache
    # ========================================

    async def get_stats(self, key: str) -> Optional[dict]:
        """Get cached stats."""
        cache_key = f'{CacheNamespace.STATS}:{key}'
        return await self._client.get_json(cache_key)

    async def set_stats(self, key: str, stats: dict, ttl: int = 60) -> None:
        """Cache stats (default 60s TTL)."""
        cache_key = f'{CacheNamespace.STATS}:{key}'
        await self._client.set_json(cache_key, stats, ttl=ttl)

    async def invalidate_stats(self, key: str) -> None:
        """Invalidate cached stats."""
        cache_key = f'{CacheNamespace.STATS}:{key}'
        await self._client.delete(cache_key)

    # ========================================
    # Maintenance
    # ========================================

    async def cleanup_expired(self) -> int:
        """Remove expired entries (in-memory mode only)."""
        return await self._client.cleanup_expired()

    def get_stats_info(self) -> dict:
        """Get cache statistics."""
        return self._client.get_stats()


# ============================================
# Singleton
# ============================================

_cache_service: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """Get the singleton CacheService instance."""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service
