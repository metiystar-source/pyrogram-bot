"""
auth_service.py

Authentication and authorization service.

Provides methods to:
- Check if a user can use the bot (not banned)
- Check if a user has a specific role
- Check if a user is an admin
- Check if a user is the owner

This service is used by the auth middleware and filters.
"""

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.config import settings
from bot.core.logger import logger
from bot.models.user import User, UserRole
from bot.services.user_service import UserService


class AuthService:
    """Authentication and authorization logic."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_service = UserService(session)

    async def authenticate_user(
        self,
        telegram_id: int,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        username: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> Optional[User]:
        """
        Authenticate a user:
        - Create or update their record
        - Check if they are banned
        - Return the user if they can use the bot, None otherwise
        """
        user = await self.user_service.get_or_create_user(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username,
            language_code=language_code,
        )

        if user.is_banned:
            logger.warning('Banned user attempted access', telegram_id=telegram_id)
            return None

        return user

    async def check_role(self, telegram_id: int, *roles: UserRole) -> bool:
        """
        Check if a user has any of the specified roles.
        Owner role always passes (can access everything).
        """
        user = await self.user_service.get_user(telegram_id)
        if not user:
            return False

        # Owner can do anything
        if user.role == UserRole.OWNER:
            return True

        return user.role in roles

    async def is_admin(self, telegram_id: int) -> bool:
        """Check if a user is an admin or owner."""
        return await self.check_role(telegram_id, UserRole.ADMIN)

    async def is_owner(self, telegram_id: int) -> bool:
        """Check if a user is the owner."""
        return telegram_id == settings.BOT_OWNER_ID

    async def require_admin(self, telegram_id: int) -> User:
        """
        Require admin access. Raises PermissionError if not admin.
        Returns the user if they are an admin.
        """
        user = await self.user_service.get_user(telegram_id)
        if not user or not user.is_admin:
            raise PermissionError('این دستور فقط برای ادمین‌ها قابل دسترسی است')
        return user

    async def require_owner(self, telegram_id: int) -> User:
        """
        Require owner access. Raises PermissionError if not owner.
        """
        user = await self.user_service.get_user(telegram_id)
        if not user or not user.is_owner:
            raise PermissionError('این دستور فقط برای مالک ربات قابل دسترسی است')
        return user
