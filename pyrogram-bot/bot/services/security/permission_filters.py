"""
permission_filters.py

Custom Pyrogram filters for permission-based access control.

These filters can be used directly in handler decorators:

    @app.on_message(filters.command('play') & permission_filter(Permission.PLAY_MEDIA))
    async def play_handler(client, message):
        ...

Usage:
    from bot.services.security.permission_filters import permission_filter

    filter = permission_filter(Permission.QUEUE_ADD)
    # or
    filter = any_permission_filter(Permission.QUEUE_ADD, Permission.QUEUE_REMOVE)
"""

from typing import Optional

from pyrogram import filters
from pyrogram.types import Message, CallbackQuery

from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.repositories.user_repository import UserRepository
from bot.services.security.permission_checker import PermissionChecker
from bot.services.security.permissions import Permission


async def _check_permission(
    user_id: int,
    permission: Permission,
) -> bool:
    """Check if a user has a single permission."""
    try:
        session = async_session_factory()
        checker = PermissionChecker(UserRepository(session))
        result = await checker.has_permission(user_id, permission)
        await session.close()
        return result
    except Exception as e:
        logger.error(
            'Permission filter check failed',
            permission=permission.value,
            error=str(e),
        )
        return False


async def _check_any_permission(
    user_id: int,
    permissions: list[Permission],
) -> bool:
    """Check if a user has any of the specified permissions."""
    try:
        session = async_session_factory()
        checker = PermissionChecker(UserRepository(session))
        result = await checker.has_any_permission(user_id, permissions)
        await session.close()
        return result
    except Exception as e:
        logger.error(
            'Permission filter check failed',
            permissions=[p.value for p in permissions],
            error=str(e),
        )
        return False


def permission_filter(permission: Permission):
    """
    Filter that only allows users with a specific permission.

    Usage:
        @app.on_message(filters.command('play') & permission_filter(Permission.PLAY_MEDIA))
    """
    async def _filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            user = update.from_user
            if not user:
                return False
            return await _check_permission(user.id, permission)
        return False

    return filters.create(_filter, name=f'Permission_{permission.value}')


def any_permission_filter(*permissions: Permission):
    """
    Filter that allows users with any of the specified permissions.

    Usage:
        @app.on_message(
            filters.command('queue')
            & any_permission_filter(Permission.QUEUE_ADD, Permission.QUEUE_REMOVE)
        )
    """
    perm_list = list(permissions)

    async def _filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            user = update.from_user
            if not user:
                return False
            return await _check_any_permission(user.id, perm_list)
        return False

    perm_names = '_'.join(p.value for p in permissions)
    return filters.create(_filter, name=f'AnyPermission_{perm_names}')


def admin_filter():
    """
    Filter that only allows admins and owner.

    Usage:
        @app.on_message(filters.command('admin') & admin_filter())
    """
    from bot.filters.custom import filter_admin
    return filter_admin


def owner_filter():
    """
    Filter that only allows the owner.

    Usage:
        @app.on_message(filters.command('shutdown') & owner_filter())
    """
    from bot.filters.custom import filter_owner
    return filter_owner


def not_banned_filter():
    """
    Filter that blocks banned users.

    Usage:
        @app.on_message(filters.command('start') & not_banned_filter())
    """
    async def _filter(_, __, update) -> bool:
        if isinstance(update, (Message, CallbackQuery)):
            user = update.from_user
            if not user:
                return True  # No user = allow (e.g. channel posts)

            try:
                session = async_session_factory()
                repo = UserRepository(session)
                db_user = await repo.get_by_telegram_id(user.id)
                await session.close()

                if db_user is None:
                    return True  # New user = allow

                return not db_user.is_banned
            except Exception as e:
                logger.error('not_banned_filter check failed', error=str(e))
                return True  # On error, allow (don't block)

        return True

    return filters.create(_filter, name='NotBanned')
