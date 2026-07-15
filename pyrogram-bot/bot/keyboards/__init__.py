"""
Keyboards package.
"""

from bot.keyboards.inline import (
    CallbackData,
    main_menu_keyboard,
    admin_panel_keyboard,
    back_keyboard,
    close_keyboard,
    profile_keyboard,
)
from bot.keyboards.reply import (
    main_reply_keyboard,
    admin_reply_keyboard,
    remove_keyboard,
)

__all__ = [
    'CallbackData',
    'main_menu_keyboard',
    'admin_panel_keyboard',
    'back_keyboard',
    'close_keyboard',
    'profile_keyboard',
    'main_reply_keyboard',
    'admin_reply_keyboard',
    'remove_keyboard',
]
