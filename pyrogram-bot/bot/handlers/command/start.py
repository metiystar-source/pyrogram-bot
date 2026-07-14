"""
start.py

/start command handler.

Greets the user and shows the main menu.
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.config import settings
from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.keyboards.inline import main_menu_keyboard
from bot.keyboards.reply import main_reply_keyboard, admin_reply_keyboard
from bot.models.user import User


class StartCommand(BaseCommandHandler):
    """Handle the /start command."""

    command = 'start'
    description = 'شروع کار با ربات'

    async def handle(self, client: Client, message: Message, user: User) -> None:
        # Check if this is a new user or returning
        is_new = user.total_commands == 1

        if is_new:
            text = Messages.WELCOME.format(
                name=user.first_name or 'دوست عزیز',
                bot_name=settings.BOT_NAME,
            )
            logger.info('New user started the bot', user_id=user.telegram_id)
        else:
            text = Messages.WELCOME_BACK.format(name=user.first_name or 'دوست عزیز')

        # Choose reply keyboard based on role
        reply_kb = admin_reply_keyboard() if user.is_admin else main_reply_keyboard()
        inline_kb = main_menu_keyboard()

        await message.reply(
            text,
            reply_markup=reply_kb,
        )
        await message.reply(
            Messages.MENU_TITLE,
            reply_markup=inline_kb,
        )


def register(app: Client) -> None:
    """Register the /start command handler."""
    handler = StartCommand()

    @app.on_message(filters.command('start') & filters.private)
    async def _start_wrapper(client: Client, message: Message) -> None:
        await handler.execute(client, message)

    logger.debug('Registered /start command', module='start')
