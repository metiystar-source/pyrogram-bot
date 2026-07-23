"""
setting_repository.py

Repository for Setting model.

Provides typed get/set/delete operations with JSON serialization.
Supports global, per-chat, and per-user settings.

SOLID:
- Single Responsibility: only persists settings
- Dependency Inversion: implements SettingService contract
"""

import json
from typing import Any, Optional

from sqlalchemy import select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.setting import Setting
from bot.repositories.base import BaseRepository


class SettingRepository(BaseRepository[Setting]):
    """Repository for Setting model."""

    model = Setting

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ========================================
    # Get operations
    # ========================================

    async def get_by_key(self, key: str) -> Optional[Setting]:
        """Get a setting by its unique key."""
        stmt = select(Setting).where(Setting.key == key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_chat(self, chat_id: int) -> list[Setting]:
        """Get all settings for a chat."""
        stmt = select(Setting).where(Setting.chat_id == chat_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_user(self, user_id: int) -> list[Setting]:
        """Get all settings for a user."""
        stmt = select(Setting).where(Setting.user_id == user_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_global_settings(self) -> list[Setting]:
        """Get all global settings (chat_id and user_id are NULL)."""
        stmt = select(Setting).where(
            Setting.chat_id.is_(None),
            Setting.user_id.is_(None),
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_value(self, key: str, default: Any = None) -> Any:
        """
        Get a setting value by key, with type parsing.

        Returns the default if the setting doesn't exist.
        """
        setting = await self.get_by_key(key)
        if setting is None:
            return default
        return self._parse_value(setting.value, setting.value_type)

    # ========================================
    # Set operations
    # ========================================

    async def set_value(
        self,
        key: str,
        value: Any,
        *,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
        description: Optional[str] = None,
    ) -> Setting:
        """
        Set a setting value, creating or updating it.

        The value type is auto-detected from the Python type.
        """
        value_str, value_type = self._serialize_value(value)

        existing = await self.get_by_key(key)
        if existing:
            existing.value = value_str
            existing.value_type = value_type
            if description is not None:
                existing.description = description
            await self.session.flush()
            return existing

        return await self.create(
            key=key,
            value=value_str,
            value_type=value_type,
            chat_id=chat_id,
            user_id=user_id,
            description=description,
        )

    async def set_global(self, key: str, value: Any, description: Optional[str] = None) -> Setting:
        """Set a global setting."""
        full_key = f'global:{key}'
        return await self.set_value(full_key, value, description=description)

    async def set_for_chat(
        self,
        chat_id: int,
        key: str,
        value: Any,
        description: Optional[str] = None,
    ) -> Setting:
        """Set a per-chat setting."""
        full_key = f'chat:{chat_id}:{key}'
        return await self.set_value(full_key, value, chat_id=chat_id, description=description)

    async def set_for_user(
        self,
        user_id: int,
        key: str,
        value: Any,
        description: Optional[str] = None,
    ) -> Setting:
        """Set a per-user setting."""
        full_key = f'user:{user_id}:{key}'
        return await self.set_value(full_key, value, user_id=user_id, description=description)

    # ========================================
    # Delete operations
    # ========================================

    async def delete_by_key(self, key: str) -> bool:
        """Delete a setting by key."""
        stmt = delete(Setting).where(Setting.key == key)
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def delete_for_chat(self, chat_id: int) -> int:
        """Delete all settings for a chat."""
        stmt = delete(Setting).where(Setting.chat_id == chat_id)
        result = await self.session.execute(stmt)
        return result.rowcount

    async def delete_for_user(self, user_id: int) -> int:
        """Delete all settings for a user."""
        stmt = delete(Setting).where(Setting.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.rowcount

    # ========================================
    # Value serialization helpers
    # ========================================

    @staticmethod
    def _serialize_value(value: Any) -> tuple[str, str]:
        """
        Serialize a Python value to (string, type_hint).

        Returns:
            Tuple of (serialized_value, type_name)
        """
        if isinstance(value, bool):
            return ('true' if value else 'false', 'bool')
        if isinstance(value, int):
            return (str(value), 'int')
        if isinstance(value, float):
            return (str(value), 'float')
        if isinstance(value, str):
            return (value, 'string')
        # Fall back to JSON for everything else (dict, list, etc.)
        return (json.dumps(value, ensure_ascii=False), 'json')

    @staticmethod
    def _parse_value(value_str: str, value_type: str) -> Any:
        """
        Parse a string value back to its Python type.

        Args:
            value_str: The serialized value
            value_type: The type hint ('string', 'int', 'float', 'bool', 'json')
        """
        if value_type == 'bool':
            return value_str.lower() in ('true', '1', 'yes')
        if value_type == 'int':
            try:
                return int(value_str)
            except ValueError:
                return 0
        if value_type == 'float':
            try:
                return float(value_str)
            except ValueError:
                return 0.0
        if value_type == 'json':
            try:
                return json.loads(value_str)
            except (json.JSONDecodeError, TypeError):
                return None
        # Default: string
        return value_str
