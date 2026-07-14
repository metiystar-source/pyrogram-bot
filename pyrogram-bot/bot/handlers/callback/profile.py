"""
profile.py

Callback handler for profile-related buttons.
"""

from pyrogram import Client, filters
from pyrogram.types import CallbackQuery

from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.handlers.callback.base import BaseCallbackHandler
from bot.i18n.messages import Messages
from bot.keyboards.inline import profile_keyboard
from bot.models.user import User
from bot.services.user_service import UserService


class ProfileCallback(BaseCallbackHandler):
    """Handle profile callback buttons."""

    callback_data = 'profile:'

    async def handle(self, client: Client, query: CallbackQuery, user: User) -> None:
        data = query.data

        if data == 'profile:refresh':
            # Refresh user data from DB
            async with async_session_factory() as session:
                service = UserService(session)
                fresh_user = await service.get_user(user.telegram_id)
                if fresh_user:
                    user = fresh_user

            await query.message.edit_text(
                Messages.profile(user),
                reply_markup=profile_keyboard(),
            )
            await query.answer('✅ بروزرسانی شد')
        else:
            await query.answer(Messages.UNKNOWN_CALLBACK)


def register(app: Client) -> None:
    """Register profile callback handler."""
    handler = ProfileCallback()

    @app.on_callback_query(filters.regex(r'^profile:'))
    async def _profile_callback_wrapper(client: Client, query: CallbackQuery) -> None:
        await handler.execute(client, query)

    logger.debug('Registered profile callback handler')
