"""
cached_setting_service.py

Setting service with Redis cache layer.

Flow:
1. Check Redis cache → if hit, return
2. If miss, query database
3. Cache the result in Redis
4. Return the value

On write operations (set/delete), invalidate the cache.

This reduces database load significantly for frequently accessed settings.

SOLID:
- Single Responsibility: manages settings with caching
- Dependency Inversion: depends on CacheService and SettingRepository
"""

from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.logger import logger
from bot.repositories.setting_repository import SettingRepository
from bot.services.cache.cache_service import get_cache_service
from bot.services.setting_service import SettingService, DEFAULT_SETTINGS


class CachedSettingService(SettingService):
    """
    Setting service with Redis/in-memory cache.

    Inherits all methods from SettingService and overrides
    get/set/delete to use cache.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self._cache = get_cache_service()

    async def get(self, key: str, default: Any = None) -> Any:
        """
        Get a setting value.

        1. Check cache → if hit, return
        2. If miss, query DB
        3. Cache the result
        4. Return value
        """
        # 1. Check cache
        cached = await self._cache.get_setting(key)
        if cached is not None:
            logger.debug('Setting cache hit', key=key)
            return cached

        # 2. Query DB
        logger.debug('Setting cache miss', key=key)
        value = await self._repo.get_value(key)

        if value is None:
            # Check defaults
            if key in DEFAULT_SETTINGS:
                value = DEFAULT_SETTINGS[key]
            else:
                return default

        # 3. Cache the result
        await self._cache.set_setting(key, value)

        return value

    async def set(self, key: str, value: Any, description: Optional[str] = None) -> None:
        """Set a setting and invalidate cache."""
        await super().set(key, value, description)
        await self._cache.invalidate_setting(key)
        logger.debug('Setting cache invalidated', key=key)

    async def delete(self, key: str) -> bool:
        """Delete a setting and invalidate cache."""
        result = await super().delete(key)
        if result:
            await self._cache.invalidate_setting(key)
        return result

    async def delete_for_chat(self, chat_id: int) -> int:
        """Delete all settings for a chat and invalidate cache."""
        count = await super().delete_for_chat(chat_id)
        await self._cache.invalidate_all_settings()
        return count

    async def delete_for_user(self, user_id: int) -> int:
        """Delete all settings for a user and invalidate cache."""
        count = await super().delete_for_user(user_id)
        await self._cache.invalidate_all_settings()
        return count
