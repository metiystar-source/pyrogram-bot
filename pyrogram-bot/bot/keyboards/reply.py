"""
reply.py

Reply keyboard builders.

These are the persistent keyboards that appear at the bottom of the chat.
"""

from pyrogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
)


def main_reply_keyboard() -> ReplyKeyboardMarkup:
    """Main reply keyboard shown to regular users."""
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton('🏠 منوی اصلی'), KeyboardButton('👤 پروفایل')],
            [KeyboardButton('📖 راهنما'), KeyboardButton('🏓 پینگ')],
        ],
        resize_keyboard=True,
        is_persistent=False,
    )


def admin_reply_keyboard() -> ReplyKeyboardMarkup:
    """Extended reply keyboard for admins."""
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton('🏠 منوی اصلی'), KeyboardButton('👤 پروفایل')],
            [KeyboardButton('📖 راهنما'), KeyboardButton('🏓 پینگ')],
            [KeyboardButton('🔧 پنل ادمین'), KeyboardButton('📊 آمار')],
        ],
        resize_keyboard=True,
        is_persistent=False,
    )


def remove_keyboard():
    """Remove the reply keyboard."""
    from pyrogram.types import ReplyKeyboardRemove
    return ReplyKeyboardRemove()
