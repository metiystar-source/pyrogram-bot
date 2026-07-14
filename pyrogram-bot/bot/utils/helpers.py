"""
helpers.py

Utility functions used across the bot.
"""

from typing import Optional

from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    User as PyrogramUser,
)


def mention_user(user: PyrogramUser) -> str:
    """
    Create a Telegram mention link for a user.

    Returns markdown like [Name](tg://user?id=123).
    """
    name = user.first_name or 'کاربر'
    return f'[{name}](tg://user?id={user.id})'


def get_user_mention_by_id(user_id: int, name: str) -> str:
    """Create a mention link from user ID and name."""
    return f'[{name}](tg://user?id={user_id})'


def split_text(text: str, max_length: int = 4096) -> list[str]:
    """
    Split long text into chunks that fit in Telegram messages.

    Tries to split at newlines first, then at spaces.
    """
    if len(text) <= max_length:
        return [text]

    chunks = []
    while text:
        if len(text) <= max_length:
            chunks.append(text)
            break

        # Try to find a newline near the limit
        split_pos = text.rfind('\n', 0, max_length)
        if split_pos == -1:
            # Try to find a space
            split_pos = text.rfind(' ', 0, max_length)
        if split_pos == -1:
            # Hard cut
            split_pos = max_length

        chunks.append(text[:split_pos])
        text = text[split_pos:].lstrip()

    return chunks


def build_pagination_keyboard(
    items: list,
    page: int,
    total_pages: int,
    callback_prefix: str,
) -> InlineKeyboardMarkup:
    """
    Build a pagination inline keyboard.

    Args:
        items: List of items for the current page
        page: Current page (1-indexed)
        total_pages: Total number of pages
        callback_prefix: Prefix for callback data (e.g. 'users:list')
    """
    buttons = []

    # Item buttons
    for item in items:
        buttons.append([
            InlineKeyboardButton(
                str(item),
                callback_data=f'{callback_prefix}:item:{item.id}',
            )
        ])

    # Pagination buttons
    nav_buttons = []
    if page > 1:
        nav_buttons.append(
            InlineKeyboardButton('◀️ قبلی', callback_data=f'{callback_prefix}:page:{page - 1}')
        )
    nav_buttons.append(
        InlineKeyboardButton(f'{page}/{total_pages}', callback_data='noop')
    )
    if page < total_pages:
        nav_buttons.append(
            InlineKeyboardButton('بعدی ▶️', callback_data=f'{callback_prefix}:page:{page + 1}')
        )

    if nav_buttons:
        buttons.append(nav_buttons)

    return InlineKeyboardMarkup(buttons)
