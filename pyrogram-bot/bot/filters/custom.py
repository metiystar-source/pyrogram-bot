"""
custom.py

Custom Pyrogram filters for role-based access control and more.

Available filters:
- filter_admin: Only admins and owner
- filter_owner: Only owner
- filter_private: Only private chats
- filter_group: Only group chats
- filter_banned: Only banned users (for warning messages)

Usage:
    from bot.filters.custom import filter_admin, filter_owner

    @app.on_message(filters.command('admin') & filter_admin)
    async def admin_command(client, message):
        ...
"""

import asyncio
from typing import Optional

from pyrogram import filters
from pyrogram.types import Message, CallbackQuery

from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.models.user import UserRole
from bot.services.auth_service import AuthService


# ============================================
# Chat type filters
# ============================================

filter_private = filters.private
filter_group = filters.group


def _create_supergroup_filter():
    """Filter that matches supergroup chats."""
    async def _supergroup_filter(_, __, message) -> bool:
        from pyrogram.enums import ChatType
        return message.chat.type == ChatType.SUPERGROUP
    return filters.create(_supergroup_filter, name='SupergroupFilter')


filter_supergroup = _create_supergroup_filter()


# ============================================
# Role-based filters (async)
# ============================================

async def _is_admin(telegram_id: int) -> bool:
    """Check if a user is an admin."""
    try:
        async with async_session_factory() as session:
            auth = AuthService(session)
            return await auth.is_admin(telegram_id)
    except Exception as e:
        logger.error('Failed to check admin status', error=str(e), telegram_id=telegram_id)
        return False


async def _is_owner(telegram_id: int) -> bool:
    """Check if a user is the owner."""
    try:
        async with async_session_factory() as session:
            auth = AuthService(session)
            return await auth.is_owner(telegram_id)
    except Exception as e:
        logger.error('Failed to check owner status', error=str(e), telegram_id=telegram_id)
        return False


async def _is_banned(telegram_id: int) -> bool:
    """Check if a user is banned."""
    try:
        async with async_session_factory() as session:
            auth = AuthService(session)
            user = await auth.user_service.get_user(telegram_id)
            return user is not None and user.is_banned
    except Exception as e:
        logger.error('Failed to check ban status', error=str(e), telegram_id=telegram_id)
        return False


# ============================================
# Filter factories
# ============================================

def create_admin_filter():
    """
    Filter that only allows admins and owner.
    Works with both Message and CallbackQuery.
    """
    async def _admin_filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            telegram_id = update.from_user.id
            return await _is_admin(telegram_id)
        return False
    return filters.create(_admin_filter, name='AdminFilter')


def create_owner_filter():
    """
    Filter that only allows the owner.
    """
    async def _owner_filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            telegram_id = update.from_user.id
            return await _is_owner(telegram_id)
        return False
    return filters.create(_owner_filter, name='OwnerFilter')


def create_role_filter(*roles: UserRole):
    """
    Filter that allows users with any of the specified roles.
    Owner always passes.

    Usage:
        @app.on_message(filters.command('x') & create_role_filter(UserRole.ADMIN))
    """
    async def _role_filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            telegram_id = update.from_user.id
            try:
                async with async_session_factory() as session:
                    auth = AuthService(session)
                    return await auth.check_role(telegram_id, *roles)
            except Exception as e:
                logger.error('Role filter failed', error=str(e))
                return False
        return False
    return filters.create(_role_filter, name=f'RoleFilter_{[r.value for r in roles]}')


def create_banned_filter():
    """Filter that matches banned users."""
    async def _banned_filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            telegram_id = update.from_user.id
            return await _is_banned(telegram_id)
        return False
    return filters.create(_banned_filter, name='BannedFilter')


# ============================================
# Pre-built filter instances
# ============================================

filter_admin = create_admin_filter()
filter_owner = create_owner_filter()
filter_banned = create_banned_filter()
