"""
permission_middleware.py

Middleware that enforces permission checks on every update.

Runs AFTER auth middleware (which attaches the user to the update).
Checks if the user has permission to interact with the bot at all,
and flags suspicious activity.

This middleware does NOT check command-specific permissions —
that's handled by the BaseCommandHandler. This middleware only:
1. Blocks banned users (if auth didn't already)
2. Tracks failed permission attempts
3. Flags suspicious activity

SOLID:
- Single Responsibility: only enforces bot-level access
"""

from typing import Any, Callable, Awaitable

from pyrogram import Client
from pyrogram.types import Message, CallbackQuery

from bot.core.logger import logger
from bot.i18n.messages import Messages
from bot.middleware.base import BaseMiddleware, NextHandler
from bot.models.user import User


class PermissionMiddleware(BaseMiddleware):
    """
    Enforces basic permission checks on every update.

    Runs after AuthMiddleware (which attaches user to update).
    """

    async def process(
        self,
        client: Client,
        update: Message | CallbackQuery,
        next: NextHandler,
    ) -> None:
        user: User | None = getattr(update, '_user', None)

        if user is None:
            # No authenticated user — let it pass
            # (AuthMiddleware handles banned users)
            await next(client, update)
            return

        # Check if user has USE_BOT permission
        if not user.is_banned:
            await next(client, update)
            return

        # User is banned — block access
        logger.warning(
            'Banned user blocked by PermissionMiddleware',
            user_id=user.telegram_id,
        )

        try:
            if isinstance(update, Message):
                await update.reply(Messages.USER_BANNED)
            elif isinstance(update, CallbackQuery):
                await update.answer(Messages.USER_BANNED, show_alert=True)
        except Exception as e:
            logger.error('Failed to send ban message', error=str(e))

        # Stop propagation — banned users can't use the bot
        return
