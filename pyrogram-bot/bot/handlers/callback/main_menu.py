"""
main_menu.py

Callback handler for main menu inline buttons.
"""

from pyrogram import Client, filters
from pyrogram.types import CallbackQuery

from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.handlers.callback.base import BaseCallbackHandler
from bot.i18n.messages import Messages
from bot.keyboards.inline import (
    CallbackData,
    main_menu_keyboard,
    back_keyboard,
)
from bot.models.user import User
from bot.services.user_service import UserService


class MainMenuCallback(BaseCallbackHandler):
    """Handle main menu callback buttons."""

    callback_data = 'menu:'

    async def handle(self, client: Client, query: CallbackQuery, user: User) -> None:
        data = query.data

        if data == CallbackData.MENU_PROFILE:
            await self._show_profile(query, user)

        elif data == CallbackData.MENU_HELP:
            await self._show_help(query, user)

        elif data == CallbackData.MENU_SETTINGS:
            await query.answer(Messages.NOT_IMPLEMENTED, show_alert=True)

        elif data == CallbackData.MENU_BACK:
            await self._show_main_menu(query)

        elif data == CallbackData.MENU_CLOSE:
            await query.message.delete()
            await query.answer('بسته شد')

        else:
            await query.answer(Messages.UNKNOWN_CALLBACK)

    async def _show_main_menu(self, query: CallbackQuery) -> None:
        await query.message.edit_text(
            Messages.MENU_TITLE,
            reply_markup=main_menu_keyboard(),
        )
        await query.answer()

    async def _show_profile(self, query: CallbackQuery, user: User) -> None:
        # Refresh user from DB
        async with async_session_factory() as session:
            service = UserService(session)
            fresh_user = await service.get_user(user.telegram_id)
            if fresh_user:
                user = fresh_user

        from bot.keyboards.inline import profile_keyboard
        await query.message.edit_text(
            Messages.profile(user),
            reply_markup=profile_keyboard(),
        )
        await query.answer()

    async def _show_help(self, query: CallbackQuery, user: User) -> None:
        text = Messages.HELP_ADMIN if user.is_admin else Messages.HELP_USER
        await query.message.edit_text(
            text,
            reply_markup=back_keyboard(),
        )
        await query.answer()


def register(app: Client) -> None:
    """Register main menu callback handler."""
    handler = MainMenuCallback()

    @app.on_callback_query(filters.regex(r'^menu:'))
    async def _menu_callback_wrapper(client: Client, query: CallbackQuery) -> None:
        await handler.execute(client, query)

    logger.debug('Registered main menu callback handler')
