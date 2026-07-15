"""
user_repository.py

Repository for User model operations.

Provides methods to:
- Find users by Telegram ID
- Create or update users from Telegram data
- Manage roles (promote/demote)
- Ban/unban users
- Track activity
"""

from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.user import User, UserRole
from bot.repositories.base import BaseRepository
from bot.utils.time_utils import utcnow


class UserRepository(BaseRepository[User]):
    """Repository for User model."""

    model = User

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Get a user by their Telegram ID."""
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        """Get a user by their Telegram username (without @)."""
        stmt = select(User).where(User.username == username.lower())
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_role(self, role: UserRole, limit: int = 100) -> Sequence[User]:
        """Get all users with a specific role."""
        stmt = select(User).where(User.role == role).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_all_admins(self) -> Sequence[User]:
        """Get all admins and owners."""
        stmt = select(User).where(User.role.in_([UserRole.OWNER, UserRole.ADMIN]))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create_or_update_from_telegram(
        self,
        telegram_id: int,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        username: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> User:
        """
        Create a new user or update their info if they already exist.
        Returns the user instance.
        """
        existing = await self.get_by_telegram_id(telegram_id)

        if existing:
            # Update existing user
            existing.first_name = first_name or existing.first_name
            existing.last_name = last_name or existing.last_name
            existing.username = username.lower() if username else None
            existing.language_code = language_code or existing.language_code
            existing.last_activity = utcnow()
            existing.total_commands += 1
            await self.session.flush()
            return existing

        # Create new user
        return await self.create(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            username=username.lower() if username else None,
            language_code=language_code,
            role=UserRole.USER,
            is_active=True,
            last_activity=utcnow(),
            total_commands=1,
        )

    async def update_role(self, telegram_id: int, role: UserRole) -> Optional[User]:
        """Update a user's role."""
        stmt = (
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(role=role)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        return await self.get_by_telegram_id(telegram_id)

    async def ban(self, telegram_id: int) -> Optional[User]:
        """Ban a user."""
        return await self.update_role(telegram_id, UserRole.BANNED)

    async def unban(self, telegram_id: int) -> Optional[User]:
        """Unban a user (set role back to USER)."""
        return await self.update_role(telegram_id, UserRole.USER)

    async def set_active(self, telegram_id: int, is_active: bool) -> Optional[User]:
        """Set the active status of a user."""
        stmt = (
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(is_active=is_active)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        return await self.get_by_telegram_id(telegram_id)

    async def update_activity(self, telegram_id: int) -> None:
        """Update the last_activity timestamp for a user."""
        stmt = (
            update(User)
            .where(User.telegram_id == telegram_id)
            .values(last_activity=utcnow())
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def get_stats(self) -> dict:
        """Get user statistics."""
        total = await self.session.scalar(select(func.count(User.id)))
        admins = await self.session.scalar(
            select(func.count(User.id)).where(
                User.role.in_([UserRole.OWNER, UserRole.ADMIN])
            )
        )
        banned = await self.session.scalar(
            select(func.count(User.id)).where(User.role == UserRole.BANNED)
        )
        active = await self.session.scalar(
            select(func.count(User.id)).where(User.is_active == True)  # noqa: E712
        )

        return {
            'total': total or 0,
            'admins': admins or 0,
            'banned': banned or 0,
            'active': active or 0,
        }
