"""
ping.py

/ping command handler.

Simple health check command. Responds with "pong" and latency.
"""

import time

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.models.user import User


class PingCommand(BaseCommandHandler):
    """Handle the /ping command."""

    command = 'ping'
    description = 'تست سرعت پاسخ'

    async def handle(self, client: Client, message: Message, user: User) -> None:
        start = time.time()
        reply = await message.reply('⏳ در حال محاسبه...')
        elapsed = (time.time() - start) * 1000

        text = f'{Messages.PONG}\n⚡️ سرعت پاسخ: {elapsed:.0f} میلی‌ثانیه'
        await reply.edit(text)


def register(app: Client) -> None:
    """Register the /ping command handler."""
    handler = PingCommand()

    @app.on_message(filters.command('ping') & filters.private)
    async def _ping_wrapper(client: Client, message: Message) -> None:
        await handler.execute(client, message)

    logger.debug('Registered /ping command', module='ping')
