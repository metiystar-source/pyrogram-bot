"""
setting.py

Key-value store for bot settings.

Stores per-chat and global settings as JSON.
Examples:
- global:default_volume → 100
- chat:123:loop_mode → "all"
- chat:123:shuffle → true

SOLID:
- Single Responsibility: only stores settings
"""

from typing import Any, Optional

from sqlalchemy import BigInteger, Integer, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from bot.models.base import BaseModel


class Setting(BaseModel):
    """
    Key-value setting storage.

    Keys follow a namespace convention:
    - "global:<key>" for global settings
    - "chat:<chat_id>:<key>" for per-chat settings
    - "user:<user_id>:<key>" for per-user settings
    """

    __tablename__ = 'settings'

    # Setting key (e.g. "global:default_volume", "chat:123:loop_mode")
    key: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # Setting value (stored as JSON string for flexibility)
    value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default='',
    )

    # Optional: which chat this setting belongs to (None = global)
    chat_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Optional: which user this setting belongs to (None = global/chat)
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Setting type hint (for parsing back)
    # One of: string, int, float, bool, json
    value_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default='string',
    )

    # Human-readable description (for admin panel)
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Whether this setting can be modified via UI
    is_editable: Mapped[int] = mapped_column(
        Integer,  # SQLite compatibility (Boolean may not work everywhere)
        nullable=False,
        default=1,
    )

    __table_args__ = (
        Index('ix_settings_chat_key', 'chat_id', 'key'),
        Index('ix_settings_user_key', 'user_id', 'key'),
    )

    def __repr__(self) -> str:
        return f'<Setting(key={self.key}, value={self.value[:50]}...)>'
