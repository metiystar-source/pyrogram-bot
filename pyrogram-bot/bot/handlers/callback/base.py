"""
base.py

Base callback query handler.

Similar to BaseCommandHandler but for callback queries
(button clicks).
"""

from abc import ABC, abstractmethod
from typing import Optional

from pyrogram import Client
from pyrogram.types import CallbackQuery

from bot.core.logger import logger
from bot.i18n.messages import Messages
from bot.models.user import User


class BaseCallbackHandler(ABC):
    """
    Base class for all callback query handlers.

    Subclasses must set:
    - callback_data: the callback data prefix to match

    And implement:
    - handle(client, query, user): the callback logic
    """

    callback_data: str = ''
    admin_only: bool = False
    owner_only: bool = False

    @abstractmethod
    async def handle(self, client: Client, query: CallbackQuery, user: User) -> None:
        """
        Handle the callback query.

        Args:
            client: Pyrogram client
            query: The callback query
            user: The authenticated user
        """
        ...

    async def execute(self, client: Client, query: CallbackQuery) -> None:
        """Execute with error handling."""
        user: Optional[User] = getattr(query, '_user', None)

        if user is None:
            await query.answer(Messages.ERROR_OCCURRED, show_alert=True)
            return

        # Check role-based access
        if self.owner_only and not user.is_owner:
            await query.answer(Messages.PERMISSION_DENIED, show_alert=True)
            return

        if self.admin_only and not user.is_admin:
            await query.answer(Messages.PERMISSION_DENIED, show_alert=True)
            return

        try:
            await self.handle(client, query, user)
        except Exception as e:
            logger.error(
                'Callback handler error',
                callback_data=self.callback_data,
                user_id=user.telegram_id,
                error=str(e),
                exc_info=True,
            )
            await query.answer(Messages.ERROR_OCCURRED, show_alert=True)
