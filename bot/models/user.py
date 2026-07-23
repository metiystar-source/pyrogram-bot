"""
user.py

User model with role-based access control.

Roles:
- OWNER: Bot owner (from BOT_OWNER_ID env var)
- ADMIN: Administrator (can manage users)
- USER: Regular user (default)

Features:
- Telegram user info caching
- Role management
- Ban/unban support
- Last activity tracking
"""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, BigInteger, String, func
from sqlalchemy.orm import Mapped, mapped_column

from bot.models.base import BaseModel


class UserRole(str, enum.Enum):
    """User roles for access control."""
    OWNER = 'owner'
    ADMIN = 'admin'
    USER = 'user'
    BANNED = 'banned'

    def __str__(self) -> str:
        return self.value


class User(BaseModel):
    """
    Represents a Telegram user who interacted with the bot.
    """

    __tablename__ = 'users'

    # Telegram user ID (unique, used for lookups)
    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        index=True,
        nullable=False,
    )

    # Telegram user info (cached)
    first_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    language_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # Role and status
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name='user_role', values_callable=lambda x: [e.value for e in x]),
        default=UserRole.USER,
        nullable=False,
        index=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # Activity tracking
    last_activity: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    total_commands: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )

    # ========================================
    # Properties
    # ========================================

    @property
    def full_name(self) -> str:
        """Get the user's full name."""
        parts = [self.first_name, self.last_name]
        return ' '.join(p for p in parts if p) or 'بدون نام'

    @property
    def is_owner(self) -> bool:
        return self.role == UserRole.OWNER

    @property
    def is_admin(self) -> bool:
        return self.role in (UserRole.OWNER, UserRole.ADMIN)

    @property
    def is_banned(self) -> bool:
        return self.role == UserRole.BANNED or not self.is_active

    @property
    def display_role(self) -> str:
        """Human-readable role name in Persian."""
        role_names = {
            UserRole.OWNER: '👑 مالک',
            UserRole.ADMIN: '🔧 ادمین',
            UserRole.USER: '👤 کاربر',
            UserRole.BANNED: '🚫 مسدود',
        }
        return role_names.get(self.role, '👤 کاربر')

    def __repr__(self) -> str:
        return f'<User(telegram_id={self.telegram_id}, role={self.role})>'
