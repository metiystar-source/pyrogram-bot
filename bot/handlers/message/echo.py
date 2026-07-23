"""
echo.py

Message handler that echoes unknown text messages.
This is a fallback handler for messages that don't match any command.
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.message.base import BaseMessageHandler
from bot.i18n.messages import Messages
from bot.models.user import User


class EchoHandler(BaseMessageHandler):
    """Echo handler for unknown messages."""

    async def handle(self, client: Client, message: Message, user: User) -> None:
        # If the message is text and not a command
        if message.text and not message.text.startswith('/'):
            await message.reply(
                f'📝 پیام شما دریافت شد:\n\n"{message.text}"\n\n'
                f'برای دیدن دستورات موجود، `/help` را بفرستید.'
            )


def register(app: Client) -> None:
    """Register the echo handler."""
    handler = EchoHandler()

    @app.on_message(filters.text & ~filters.command([]) & filters.private, group=0)
    async def _echo_wrapper(client: Client, message: Message) -> None:
        await handler.execute(client, message)

    logger.debug('Registered echo message handler')
