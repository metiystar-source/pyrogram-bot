"""
event_log.py

Event log for system events.

Stores a record of system-level events:
- Voice chat join/leave/reconnect
- Media player play/pause/stop/error
- Queue track added/removed/finished
- Bot startup/shutdown

This is separate from AuditLog (which is for security events).
EventLog is for operational/debugging events.

SOLID:
- Single Responsibility: stores system event log
"""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    Float,
    Integer,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from bot.models.base import BaseModel


class EventCategory(str, enum.Enum):
    """Category of system events."""

    VOICE_CHAT = 'voice_chat'
    MEDIA_PLAYER = 'media_player'
    QUEUE = 'queue'
    BOT = 'bot'
    DATABASE = 'database'
    NETWORK = 'network'
    SYSTEM = 'system'

    def __str__(self) -> str:
        return self.value


class EventLevel(str, enum.Enum):
    """Severity level of events."""

    DEBUG = 'debug'
    INFO = 'info'
    WARNING = 'warning'
    ERROR = 'error'
    CRITICAL = 'critical'

    def __str__(self) -> str:
        return self.value


class EventLog(BaseModel):
    """
    System event log entry.
    """

    __tablename__ = 'event_logs'

    # Event category
    category: Mapped[EventCategory] = mapped_column(
        Enum(EventCategory, name='event_category', values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
    )

    # Event type (e.g. "vc_joined", "mp_play_started", "queue_track_added")
    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    # Severity level
    level: Mapped[EventLevel] = mapped_column(
        Enum(EventLevel, name='event_level', values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=EventLevel.INFO,
        index=True,
    )

    # Chat where the event occurred (if applicable)
    chat_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # User who triggered the event (if applicable)
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Human-readable message
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Structured data (JSON string)
    data: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Duration of the operation (if applicable, in seconds)
    duration_seconds: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # Error details (if level is ERROR/CRITICAL)
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    error_stack: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # When the event occurred
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    __table_args__ = (
        Index('ix_event_logs_category_type', 'category', 'event_type'),
        Index('ix_event_logs_level_timestamp', 'level', 'timestamp'),
        Index('ix_event_logs_chat_timestamp', 'chat_id', 'timestamp'),
    )

    def __repr__(self) -> str:
        return (
            f'<EventLog(category={self.category}, '
            f'type={self.event_type}, '
            f'level={self.level})>'
        )
