"""
help.py

/help command handler.

Shows different help text based on user role.
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.models.user import User


class HelpCommand(BaseCommandHandler):
    """Handle the /help command."""

    command = 'help'
    description = 'نمایش راهنما'

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if user.is_admin:
            text = Messages.HELP_ADMIN
        else:
            text = Messages.HELP_USER

        await message.reply(text)


def register(app: Client) -> None:
    """Register the /help command handler."""
    handler = HelpCommand()

    @app.on_message(filters.command('help') & filters.private)
    async def _help_wrapper(client: Client, message: Message) -> None:
        await handler.execute(client, message)

    logger.debug('Registered /help command', module='help')
