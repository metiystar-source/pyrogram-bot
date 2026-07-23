"""
welcome.py

Message handler that welcomes new chat members in groups.
"""

from pyrogram import Client, filters
from pyrogram.types import Message, ChatMemberUpdated

from bot.core.config import settings
from bot.core.logger import logger
from bot.handlers.message.base import BaseMessageHandler
from bot.i18n.messages import Messages
from bot.models.user import User


class WelcomeHandler(BaseMessageHandler):
    """Welcome new members in group chats."""

    async def handle(self, client: Client, message: Message, user: User) -> None:
        # Check for new members
        if not message.new_chat_members:
            return

        for member in message.new_chat_members:
            # Don't welcome the bot itself
            if member.id == client.me.id:
                await message.reply('🙏 ممنون که اضافه کردید!')
                continue

            name = member.first_name or 'دوست عزیز'
            text = (
                f'👋 خوش آمدی {name}!\n\n'
                f'به گروه ما خوش اومدی. '
                f'برای دیدن دستورات ربات، `/help` رو بفرست.'
            )
            await message.reply(text)


def register(app: Client) -> None:
    """Register the welcome handler."""
    handler = WelcomeHandler()

    @app.on_message(filters.new_chat_members, group=0)
    async def _welcome_wrapper(client: Client, message: Message) -> None:
        await handler.execute(client, message)

    logger.debug('Registered welcome message handler')
