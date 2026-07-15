"""
base.py

Base message handler.

For non-command messages (text, media, etc.).
"""

from abc import ABC, abstractmethod
from typing import Optional

from pyrogram import Client
from pyrogram.types import Message

from bot.core.logger import logger
from bot.i18n.messages import Messages
from bot.models.user import User


class BaseMessageHandler(ABC):
    """
    Base class for all message handlers.

    Subclasses must implement:
    - handle(client, message, user): the message logic
    """

    @abstractmethod
    async def handle(self, client: Client, message: Message, user: User) -> None:
        """
        Handle the message.

        Args:
            client: Pyrogram client
            message: The incoming message
            user: The authenticated user
        """
        ...

    async def execute(self, client: Client, message: Message) -> None:
        """Execute with error handling."""
        user: Optional[User] = getattr(message, '_user', None)

        if user is None:
            return  # Skip messages without authenticated user

        try:
            await self.handle(client, message, user)
        except Exception as e:
            logger.error(
                'Message handler error',
                handler=self.__class__.__name__,
                user_id=user.telegram_id,
                error=str(e),
                exc_info=True,
            )
