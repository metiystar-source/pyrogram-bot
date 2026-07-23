"""
inline.py

Inline keyboard builders.

Each function returns an InlineKeyboardMarkup.
Centralized so all keyboards are consistent.

SOLID:
- Single Responsibility: only builds keyboards
"""

from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)


# ============================================
# Callback data prefixes
# ============================================

class CallbackData:
    """Constants for callback data strings."""

    # Main menu
    MENU_PROFILE = 'menu:profile'
    MENU_HELP = 'menu:help'
    MENU_SETTINGS = 'menu:settings'
    MENU_BACK = 'menu:back'
    MENU_CLOSE = 'menu:close'

    # Admin
    ADMIN_STATS = 'admin:stats'
    ADMIN_USERS = 'admin:users'
    ADMIN_BROADCAST = 'admin:broadcast'

    # Profile
    PROFILE_REFRESH = 'profile:refresh'


# ============================================
# Keyboards
# ============================================

def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main menu inline keyboard."""
    from bot.i18n.messages import Messages

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(Messages.BTN_PROFILE, callback_data=CallbackData.MENU_PROFILE),
            InlineKeyboardButton(Messages.BTN_HELP, callback_data=CallbackData.MENU_HELP),
        ],
        [
            InlineKeyboardButton(Messages.BTN_SETTINGS, callback_data=CallbackData.MENU_SETTINGS),
        ],
        [
            InlineKeyboardButton(Messages.BTN_CLOSE, callback_data=CallbackData.MENU_CLOSE),
        ],
    ])


def admin_panel_keyboard() -> InlineKeyboardMarkup:
    """Admin panel inline keyboard."""
    from bot.i18n.messages import Messages

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(Messages.BTN_STATS, callback_data=CallbackData.ADMIN_STATS),
            InlineKeyboardButton(Messages.BTN_USERS, callback_data=CallbackData.ADMIN_USERS),
        ],
        [
            InlineKeyboardButton(Messages.BTN_BROADCAST, callback_data=CallbackData.ADMIN_BROADCAST),
        ],
        [
            InlineKeyboardButton(Messages.BTN_BACK, callback_data=CallbackData.MENU_BACK),
        ],
    ])


def back_keyboard(callback_data: str = CallbackData.MENU_BACK) -> InlineKeyboardMarkup:
    """Keyboard with a single back button."""
    from bot.i18n.messages import Messages

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(Messages.BTN_BACK, callback_data=callback_data)]
    ])


def close_keyboard() -> InlineKeyboardMarkup:
    """Keyboard with a single close button."""
    from bot.i18n.messages import Messages

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(Messages.BTN_CLOSE, callback_data=CallbackData.MENU_CLOSE)]
    ])


def profile_keyboard() -> InlineKeyboardMarkup:
    """Profile keyboard with refresh button."""
    from bot.i18n.messages import Messages

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton('🔄 بروزرسانی', callback_data=CallbackData.PROFILE_REFRESH),
        ],
        [
            InlineKeyboardButton(Messages.BTN_BACK, callback_data=CallbackData.MENU_BACK),
        ],
    ])
