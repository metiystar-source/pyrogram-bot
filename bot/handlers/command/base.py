"""
base.py

Base command handler.

Provides common functionality for all command handlers:
- Access to the authenticated user (set by AuthMiddleware)
- Permission checking (granular or role-based)
- Error handling wrapper
- Helper methods for common responses

Subclasses must implement the `handle` method.

Permission options:
    # Option 1: Legacy role-based (backward compatible)
    class MyCommand(BaseCommandHandler):
        command = 'mycommand'
        admin_only = True

    # Option 2: Granular permission (recommended)
    class MyCommand(BaseCommandHandler):
        command = 'mycommand'
        required_permission = Permission.QUEUE_ADD

    # Option 3: Multiple permissions (any of)
    class MyCommand(BaseCommandHandler):
        command = 'mycommand'
        required_permissions = [Permission.QUEUE_ADD, Permission.QUEUE_REMOVE]

    # Option 4: Owner only
    class MyCommand(BaseCommandHandler):
        command = 'mycommand'
        owner_only = True

Usage:
    class StartCommand(BaseCommandHandler):
        command = 'start'
        description = 'شروع کار با ربات'

        async def handle(self, client, message, user):
            await message.reply('Hello!')
"""

from abc import ABC, abstractmethod
from typing import Optional, Sequence

from pyrogram import Client
from pyrogram.types import Message

from bot.core.config import settings
from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.i18n.messages import Messages
from bot.models.user import User


class BaseCommandHandler(ABC):
    """
    Base class for all command handlers.

    Subclasses must set:
    - command: the command name (without /)
    - description: short Persian description

    And implement:
    - handle(client, message, user): the command logic

    Permission attributes (set one):
    - owner_only: bool — only owner can use
    - admin_only: bool — only admins can use (legacy)
    - required_permission: Permission — users with this permission
    - required_permissions: Sequence[Permission] — users with any of these
    """

    command: str = ''
    description: str = ''
    admin_only: bool = False
    owner_only: bool = False
    required_permission: Optional['Permission'] = None  # type: ignore # noqa: F821
    required_permissions: Optional[Sequence['Permission']] = None  # type: ignore # noqa: F821

    @abstractmethod
    async def handle(self, client: Client, message: Message, user: User) -> None:
        """
        Handle the command.

        Args:
            client: Pyrogram client
            message: The message that triggered the command
            user: The authenticated user (set by AuthMiddleware)
        """
        ...

    async def execute(self, client: Client, message: Message) -> None:
        """
        Execute the command with permission checks and error handling.

        This is the entry point registered with Pyrogram.
        """
        # Get the user attached by AuthMiddleware
        user: Optional[User] = getattr(message, '_user', None)

        if user is None:
            logger.warning('No user attached to message', command=self.command)
            await message.reply(Messages.ERROR_OCCURRED)
            return

        # ========================================
        # Permission checks
        # ========================================

        # Option 1: Owner only
        if self.owner_only:
            if not user.is_owner:
                logger.info(
                    'Permission denied: owner only',
                    command=self.command,
                    user_id=user.telegram_id,
                    role=user.role.value,
                )
                await message.reply(Messages.PERMISSION_DENIED)
                return

        # Option 2: Admin only (legacy)
        elif self.admin_only:
            if not user.is_admin:
                logger.info(
                    'Permission denied: admin only',
                    command=self.command,
                    user_id=user.telegram_id,
                    role=user.role.value,
                )
                await message.reply(Messages.PERMISSION_DENIED)
                return

        # Option 3: Granular permission
        elif self.required_permission is not None:
            has_perm = await self._check_permission(user, self.required_permission)
            if not has_perm:
                logger.info(
                    'Permission denied: missing permission',
                    command=self.command,
                    user_id=user.telegram_id,
                    role=user.role.value,
                    required_permission=self.required_permission.value,
                )
                await message.reply(Messages.PERMISSION_DENIED)
                return

        # Option 4: Multiple permissions (any of)
        elif self.required_permissions:
            has_any = await self._check_any_permission(user, self.required_permissions)
            if not has_any:
                logger.info(
                    'Permission denied: missing any permission',
                    command=self.command,
                    user_id=user.telegram_id,
                    role=user.role.value,
                    required_permissions=[p.value for p in self.required_permissions],
                )
                await message.reply(Messages.PERMISSION_DENIED)
                return

        # Execute with error handling
        try:
            await self.handle(client, message, user)
        except PermissionError as e:
            await message.reply(str(e))
        except Exception as e:
            logger.error(
                'Command handler error',
                command=self.command,
                user_id=user.telegram_id,
                error=str(e),
                exc_info=True,
            )
            await message.reply(Messages.ERROR_OCCURRED)

    # ========================================
    # Permission check helpers
    # ========================================

    async def _check_permission(self, user: User, permission: 'Permission') -> bool:  # type: ignore # noqa: F821
        """
        Check if a user has a specific permission.

        Uses the SecurityManager if available, otherwise falls back
        to role-based checks.
        """
        try:
            from bot.services.security.registry import get_security_manager
            sm = get_security_manager()
            if sm is not None and sm._started:
                return await sm.has_permission(user.telegram_id, permission)
        except Exception as e:
            logger.warning(
                'SecurityManager check failed, falling back to role check',
                error=str(e),
            )

        # Fallback: check role directly
        return self._fallback_permission_check(user, permission)

    async def _check_any_permission(
        self,
        user: User,
        permissions: Sequence['Permission'],  # type: ignore # noqa: F821
    ) -> bool:
        """Check if a user has any of the specified permissions."""
        try:
            from bot.services.security.registry import get_security_manager
            sm = get_security_manager()
            if sm is not None and sm._started:
                return await sm.has_any_permission(user.telegram_id, permissions)
        except Exception as e:
            logger.warning(
                'SecurityManager check failed, falling back to role check',
                error=str(e),
            )

        # Fallback: check each permission
        for perm in permissions:
            if self._fallback_permission_check(user, perm):
                return True
        return False

    @staticmethod
    def _fallback_permission_check(user: User, permission: 'Permission') -> bool:  # type: ignore # noqa: F821
        """
        Fallback permission check when SecurityManager is not available.

        Uses the role definitions directly.
        """
        from bot.services.security.roles import get_role

        if user.is_banned:
            return False

        role_def = get_role(user.role.value)
        if role_def is None:
            return False

        return role_def.has_permission(permission)

    @staticmethod
    def get_user_from_update(update: Message) -> Optional[User]:
        """Get the User object attached by AuthMiddleware."""
        return getattr(update, '_user', None)
