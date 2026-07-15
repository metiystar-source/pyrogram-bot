"""
logging.py

Logging middleware.

Logs every incoming update (message or callback query) with:
- User info (ID, name, username)
- Chat info (type, ID)
- Update content (text, command, callback data)
- Timestamp

SOLID:
- Single Responsibility: only logs updates
"""

from typing import Any, Callable, Awaitable

from pyrogram import Client
from pyrogram.types import Message, CallbackQuery

from bot.core.logger import logger
from bot.middleware.base import BaseMiddleware, NextHandler


class LoggingMiddleware(BaseMiddleware):
    """Logs all incoming updates."""

    async def process(
        self,
        client: Client,
        update: Message | CallbackQuery,
        next: NextHandler,
    ) -> None:
        # Extract common info
        user = update.from_user
        user_info = {
            'user_id': user.id if user else None,
            'username': user.username if user else None,
            'first_name': user.first_name if user else None,
        }

        if isinstance(update, Message):
            chat_info = {
                'chat_id': update.chat.id,
                'chat_type': update.chat.type.value if update.chat.type else None,
            }
            content_info = {
                'text': update.text[:200] if update.text else None,
                'caption': update.caption[:200] if update.caption else None,
                'is_command': bool(update.command),
                'command': update.command[0] if update.command else None,
            }
        elif isinstance(update, CallbackQuery):
            chat_info = {
                'chat_id': update.message.chat.id if update.message else None,
                'chat_type': 'callback',
            }
            content_info = {
                'callback_data': update.data,
            }
        else:
            chat_info = {}
            content_info = {'update_type': type(update).__name__}

        logger.info(
            'Update received',
            **user_info,
            **chat_info,
            **content_info,
        )

        # Continue to next middleware/handler
        await next(client, update)
