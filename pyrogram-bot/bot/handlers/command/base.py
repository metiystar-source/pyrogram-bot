"""
base.py

Base command handler.

Provides common functionality for all command handlers:
- Access to the authenticated user (set by AuthMiddleware)
- Error handling wrapper
- Database session management
- Helper methods for common responses

Subclasses must implement the `handle` method.

Usage:
    class StartCommand(BaseCommandHandler):
        command = 'start'
        description = 'شروع کار با ربات'

        async def handle(self, client, message, user):
            await message.reply('Hello!')
"""

from abc import ABC, abstractmethod
from typing import Optional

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
    """

    command: str = ''
    description: str = ''
    admin_only: bool = False
    owner_only: bool = False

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
        Execute the command with error handling.

        This is the entry point registered with Pyrogram.
        """
        # Get the user attached by AuthMiddleware
        user: Optional[User] = getattr(message, '_user', None)

        if user is None:
            logger.warning('No user attached to message', command=self.command)
            await message.reply(Messages.ERROR_OCCURRED)
            return

        # Check role-based access
        if self.owner_only and not user.is_owner:
            await message.reply(Messages.PERMISSION_DENIED)
            return

        if self.admin_only and not user.is_admin:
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

    @staticmethod
    def get_user_from_update(update: Message) -> Optional[User]:
        """Get the User object attached by AuthMiddleware."""
        return getattr(update, '_user', None)
