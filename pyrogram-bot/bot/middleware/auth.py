"""
auth.py

Authentication middleware.

For every update:
1. Authenticate the user (create or update their record in DB)
2. Attach the User object to update for handlers to access
3. If the user is banned, send a warning and stop propagation

Handlers can access the user via:
    user = update._user  # noqa: SLF001
    if user.is_admin:
        ...

SOLID:
- Single Responsibility: only handles authentication
"""

from typing import Any, Callable, Awaitable

from pyrogram import Client
from pyrogram.types import Message, CallbackQuery

from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.i18n.messages import Messages
from bot.middleware.base import BaseMiddleware, NextHandler
from bot.services.auth_service import AuthService


class AuthMiddleware(BaseMiddleware):
    """Authenticates users and attaches the User object to updates."""

    async def process(
        self,
        client: Client,
        update: Message | CallbackQuery,
        next: NextHandler,
    ) -> None:
        user = update.from_user
        if not user:
            # No user (e.g., channel posts) — skip auth
            await next(client, update)
            return

        # Authenticate via database
        async with async_session_factory() as session:
            auth = AuthService(session)
            db_user = await auth.authenticate_user(
                telegram_id=user.id,
                first_name=user.first_name,
                last_name=user.last_name,
                username=user.username,
                language_code=user.language_code,
            )

        if db_user is None:
            # User is banned
            logger.warning('Banned user blocked', user_id=user.id)
            try:
                if isinstance(update, Message):
                    await update.reply(Messages.USER_BANNED)
                elif isinstance(update, CallbackQuery):
                    await update.answer(Messages.USER_BANNED, show_alert=True)
            except Exception as e:
                logger.error('Failed to send ban message', error=str(e))
            # Stop propagation — banned users can't use the bot
            return

        # Attach user to update for handlers to access
        # Using a private attribute (prefixed with _)
        setattr(update, '_user', db_user)

        # Continue to next middleware/handler
        await next(client, update)
