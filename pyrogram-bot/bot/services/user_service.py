"""
user_service.py

User business logic service.

Coordinates between repositories and provides high-level operations
that handlers can call without knowing about database details.

SOLID:
- Single Responsibility: handles user-related business logic
- Dependency Inversion: depends on UserRepository abstraction
"""

from typing import Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.config import settings
from bot.core.logger import logger
from bot.models.user import User, UserRole
from bot.repositories.user_repository import UserRepository


class UserService:
    """High-level user operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)

    async def get_or_create_user(
        self,
        telegram_id: int,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        username: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> User:
        """
        Get an existing user or create a new one.

        If the user is the bot owner (from BOT_OWNER_ID), they are
        automatically assigned the OWNER role.
        """
        user = await self.user_repo.create_or_update_from_telegram(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
            language_code=language_code,
        )

        # Auto-assign OWNER role if this is the bot owner
        if telegram_id == settings.BOT_OWNER_ID and user.role != UserRole.OWNER:
            logger.info('Auto-assigning OWNER role', telegram_id=telegram_id)
            user = await self.user_repo.update_role(telegram_id, UserRole.OWNER)

        await self.session.commit()
        return user

    async def get_user(self, telegram_id: int) -> Optional[User]:
        """Get a user by Telegram ID."""
        return await self.user_repo.get_by_telegram_id(telegram_id)

    async def promote_to_admin(self, telegram_id: int) -> Optional[User]:
        """Promote a user to admin."""
        logger.info('Promoting user to admin', telegram_id=telegram_id)
        user = await self.user_repo.update_role(telegram_id, UserRole.ADMIN)
        await self.session.commit()
        return user

    async def demote_to_user(self, telegram_id: int) -> Optional[User]:
        """Demote an admin back to regular user."""
        logger.info('Demoting user to regular', telegram_id=telegram_id)
        user = await self.user_repo.update_role(telegram_id, UserRole.USER)
        await self.session.commit()
        return user

    async def ban_user(self, telegram_id: int) -> Optional[User]:
        """Ban a user."""
        user = await self.user_repo.get_by_telegram_id(telegram_id)
        if user and user.role == UserRole.OWNER:
            raise ValueError('Cannot ban the bot owner')
        logger.info('Banning user', telegram_id=telegram_id)
        user = await self.user_repo.ban(telegram_id)
        await self.session.commit()
        return user

    async def unban_user(self, telegram_id: int) -> Optional[User]:
        """Unban a user."""
        logger.info('Unbanning user', telegram_id=telegram_id)
        user = await self.user_repo.unban(telegram_id)
        await self.session.commit()
        return user

    async def get_all_admins(self) -> Sequence[User]:
        """Get all admins and owners."""
        return await self.user_repo.get_all_admins()

    async def get_stats(self) -> dict:
        """Get user statistics."""
        return await self.user_repo.get_stats()

    async def update_activity(self, telegram_id: int) -> None:
        """Update last activity timestamp."""
        await self.user_repo.update_activity(telegram_id)
        await self.session.commit()
