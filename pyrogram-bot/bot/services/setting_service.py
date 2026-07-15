"""
setting_service.py

High-level setting service.

Provides typed access to bot settings with caching and defaults.
Handles global, per-chat, and per-user settings.

SOLID:
- Single Responsibility: manages settings
- Dependency Inversion: depends on SettingRepository
"""

import json
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.logger import logger
from bot.repositories.setting_repository import SettingRepository


# ============================================
# Default settings
# ============================================

DEFAULT_SETTINGS: dict[str, Any] = {
    # Global defaults
    'global:default_volume': 100,
    'global:default_quality': 'medium',
    'global:max_queue_size': 100,
    'global:rate_limit_window': 60,
    'global:rate_limit_max': 20,

    # Voice chat defaults
    'global:vc_reconnect_attempts': 5,
    'global:vc_reconnect_delay': 1.0,
    'global:vc_monitor_interval': 30,

    # Media player defaults
    'global:mp_max_file_size_mb': 100,
    'global:mp_max_duration_minutes': 60,

    # Feature flags
    'global:feature_voice_chat': True,
    'global:feature_media_player': True,
    'global:feature_queue': True,
    'global:feature_security': True,

    # Logging
    'global:log_level': 'INFO',
    'global:audit_log_retention_days': 90,
    'global:event_log_retention_days': 30,
}


class SettingService:
    """
    High-level setting access with defaults and caching.

    Usage:
        service = SettingService(session)
        volume = await service.get('global:default_volume', default=100)
        await service.set('global:default_volume', 80)
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._repo = SettingRepository(session)

    async def get(self, key: str, default: Any = None) -> Any:
        """
        Get a setting value by key.

        If the setting doesn't exist, checks DEFAULT_SETTINGS.
        If still not found, returns the provided default.
        """
        value = await self._repo.get_value(key)
        if value is not None:
            return value

        # Check defaults
        if key in DEFAULT_SETTINGS:
            return DEFAULT_SETTINGS[key]

        return default

    async def set(self, key: str, value: Any, description: Optional[str] = None) -> None:
        """Set a setting value."""
        await self._repo.set_value(key, value, description=description)
        await self.session.commit()

        logger.info(
            'Setting updated',
            key=key,
            value_type=type(value).__name__,
        )

    async def get_global(self, key: str, default: Any = None) -> Any:
        """Get a global setting."""
        full_key = f'global:{key}'
        value = await self._repo.get_value(full_key)
        if value is not None:
            return value
        if full_key in DEFAULT_SETTINGS:
            return DEFAULT_SETTINGS[full_key]
        return default

    async def set_global(self, key: str, value: Any, description: Optional[str] = None) -> None:
        """Set a global setting."""
        await self._repo.set_global(key, value, description=description)
        await self.session.commit()

    async def get_for_chat(self, chat_id: int, key: str, default: Any = None) -> Any:
        """Get a per-chat setting."""
        full_key = f'chat:{chat_id}:{key}'
        return await self._repo.get_value(full_key, default=default)

    async def set_for_chat(
        self,
        chat_id: int,
        key: str,
        value: Any,
        description: Optional[str] = None,
    ) -> None:
        """Set a per-chat setting."""
        await self._repo.set_for_chat(chat_id, key, value, description=description)
        await self.session.commit()

    async def get_for_user(self, user_id: int, key: str, default: Any = None) -> Any:
        """Get a per-user setting."""
        full_key = f'user:{user_id}:{key}'
        return await self._repo.get_value(full_key, default=default)

    async def set_for_user(
        self,
        user_id: int,
        key: str,
        value: Any,
        description: Optional[str] = None,
    ) -> None:
        """Set a per-user setting."""
        await self._repo.set_for_user(user_id, key, value, description=description)
        await self.session.commit()

    async def delete(self, key: str) -> bool:
        """Delete a setting."""
        result = await self._repo.delete_by_key(key)
        if result:
            await self.session.commit()
            logger.info('Setting deleted', key=key)
        return result

    async def delete_for_chat(self, chat_id: int) -> int:
        """Delete all settings for a chat."""
        count = await self._repo.delete_for_chat(chat_id)
        await self.session.commit()
        logger.info('Chat settings deleted', chat_id=chat_id, count=count)
        return count

    async def delete_for_user(self, user_id: int) -> int:
        """Delete all settings for a user."""
        count = await self._repo.delete_for_user(user_id)
        await self.session.commit()
        logger.info('User settings deleted', user_id=user_id, count=count)
        return count

    async def list_settings(
        self,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> list[dict]:
        """List all settings, optionally filtered by chat or user."""
        if chat_id is not None:
            settings = await self._repo.get_by_chat(chat_id)
        elif user_id is not None:
            settings = await self._repo.get_by_user(user_id)
        else:
            settings = await self._repo.get_global_settings()

        return [
            {
                'key': s.key,
                'value': s.value,
                'type': s.value_type,
                'description': s.description,
            }
            for s in settings
        ]

    async def initialize_defaults(self) -> int:
        """
        Initialize default settings if they don't exist.

        Call this once at bot startup.

        Returns:
            Number of settings created
        """
        created = 0
        for key, value in DEFAULT_SETTINGS.items():
            existing = await self._repo.get_by_key(key)
            if existing is None:
                await self._repo.set_value(key, value, description=f'Default: {key}')
                created += 1

        if created > 0:
            await self.session.commit()
            logger.info('Default settings initialized', count=created)

        return created
