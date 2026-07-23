"""
queue_track.py

Persistent queue track storage.

Stores the state of each track in a chat's queue so that:
- Queue survives bot restarts
- Queue can be restored on reconnect
- Playback position can be resumed

SOLID:
- Single Responsibility: stores queue track data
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


class TrackStatus(str, enum.Enum):
    """Status of a track in the queue."""

    PENDING = 'pending'      # In queue, waiting to play
    PLAYING = 'playing'      # Currently playing
    PLAYED = 'played'        # Finished playing
    SKIPPED = 'skipped'      # Skipped by user
    FAILED = 'failed'        # Failed to play (error)
    PAUSED = 'paused'        # Paused mid-playback

    def __str__(self) -> str:
        return self.value


class QueueTrack(BaseModel):
    """
    A track in a persistent playback queue.

    Each track is associated with a chat and has a position
    in the queue. This allows restoring the queue after restarts.
    """

    __tablename__ = 'queue_tracks'

    # Which chat this track belongs to
    chat_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        index=True,
    )

    # Position in the queue (0-indexed)
    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # Track source (file path or URL)
    source: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Display title
    title: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    # Media type (audio/video)
    media_type: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )

    # Duration in seconds (if known)
    duration_seconds: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )

    # Current playback position (seconds) — for resume
    playback_position: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )

    # Track status
    status: Mapped[TrackStatus] = mapped_column(
        Enum(TrackStatus, name='track_status', values_callable=lambda x: [e.value for e in x]),
        default=TrackStatus.PENDING,
        nullable=False,
        index=True,
    )

    # Who added this track
    added_by_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Who added this track (display name for logging)
    added_by_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    # Quality setting when this track was added
    quality: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )

    # When playback started (if status is PLAYING/PAUSED/PLAYED)
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # When playback ended (if status is PLAYED/SKIPPED/FAILED)
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Error message (if status is FAILED)
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Queue state at time of this track
    # (loop mode, shuffle, volume — snapshot for restore)
    loop_mode: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )

    shuffle_mode: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )

    volume: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    __table_args__ = (
        Index('ix_queue_tracks_chat_position', 'chat_id', 'position'),
        Index('ix_queue_tracks_chat_status', 'chat_id', 'status'),
    )

    def __repr__(self) -> str:
        return (
            f'<QueueTrack(chat_id={self.chat_id}, '
            f'position={self.position}, '
            f'title={self.title})>'
        )
