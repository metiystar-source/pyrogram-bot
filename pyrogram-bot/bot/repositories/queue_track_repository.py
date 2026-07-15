"""
queue_track_repository.py

Repository for QueueTrack model.

Provides operations to persist and restore queue state per chat.

SOLID:
- Single Responsibility: only persists queue tracks
"""

from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import select, delete, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.queue_track import QueueTrack, TrackStatus
from bot.repositories.base import BaseRepository
from bot.utils.time_utils import utcnow


class QueueTrackRepository(BaseRepository[QueueTrack]):
    """Repository for QueueTrack model."""

    model = QueueTrack

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ========================================
    # Get operations
    # ========================================

    async def get_by_chat(self, chat_id: int) -> Sequence[QueueTrack]:
        """Get all tracks for a chat, ordered by position."""
        stmt = (
            select(QueueTrack)
            .where(QueueTrack.chat_id == chat_id)
            .order_by(QueueTrack.position)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_pending(self, chat_id: int) -> Sequence[QueueTrack]:
        """Get all pending tracks for a chat (in queue, not yet played)."""
        stmt = (
            select(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status == TrackStatus.PENDING,
            )
            .order_by(QueueTrack.position)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_current(self, chat_id: int) -> Optional[QueueTrack]:
        """Get the currently playing track for a chat."""
        stmt = (
            select(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status.in_([TrackStatus.PLAYING, TrackStatus.PAUSED]),
            )
            .order_by(QueueTrack.position)
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_position(self, chat_id: int, position: int) -> Optional[QueueTrack]:
        """Get a track by its position in a chat's queue."""
        stmt = (
            select(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.position == position,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_history(
        self,
        chat_id: int,
        limit: int = 10,
    ) -> Sequence[QueueTrack]:
        """Get recently played tracks for a chat."""
        stmt = (
            select(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status.in_([TrackStatus.PLAYED, TrackStatus.SKIPPED, TrackStatus.FAILED]),
            )
            .order_by(QueueTrack.ended_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_pending(self, chat_id: int) -> int:
        """Count pending tracks for a chat."""
        stmt = (
            select(func.count())
            .select_from(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status == TrackStatus.PENDING,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one() or 0

    async def get_max_position(self, chat_id: int) -> int:
        """Get the highest position for a chat (or 0 if empty)."""
        stmt = (
            select(func.max(QueueTrack.position))
            .where(QueueTrack.chat_id == chat_id)
        )
        result = await self.session.execute(stmt)
        max_pos = result.scalar_one()
        return max_pos if max_pos is not None else 0

    # ========================================
    # Add operations
    # ========================================

    async def add_track(
        self,
        chat_id: int,
        source: str,
        title: Optional[str] = None,
        media_type: Optional[str] = None,
        duration_seconds: Optional[float] = None,
        added_by_user_id: Optional[int] = None,
        added_by_name: Optional[str] = None,
        quality: Optional[str] = None,
    ) -> QueueTrack:
        """Add a track to the end of a chat's queue."""
        max_pos = await self.get_max_position(chat_id)
        return await self.create(
            chat_id=chat_id,
            position=max_pos + 1,
            source=source,
            title=title,
            media_type=media_type,
            duration_seconds=duration_seconds,
            added_by_user_id=added_by_user_id,
            added_by_name=added_by_name,
            quality=quality,
            status=TrackStatus.PENDING,
        )

    # ========================================
    # Update operations
    # ========================================

    async def update_status(
        self,
        track_id: int,
        status: TrackStatus,
        error_message: Optional[str] = None,
    ) -> Optional[QueueTrack]:
        """Update the status of a track."""
        updates: dict = {
            'status': status,
        }

        if status == TrackStatus.PLAYING:
            updates['started_at'] = utcnow()
        elif status in (TrackStatus.PLAYED, TrackStatus.SKIPPED, TrackStatus.FAILED):
            updates['ended_at'] = utcnow()
            if error_message:
                updates['error_message'] = error_message

        stmt = (
            update(QueueTrack)
            .where(QueueTrack.id == track_id)
            .values(**updates)
        )
        await self.session.execute(stmt)
        await self.session.flush()
        return await self.get_by_id(track_id)

    async def update_playback_position(
        self,
        track_id: int,
        position: float,
    ) -> None:
        """Update the playback position of a track (for resume)."""
        stmt = (
            update(QueueTrack)
            .where(QueueTrack.id == track_id)
            .values(playback_position=position)
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def update_queue_state(
        self,
        chat_id: int,
        loop_mode: Optional[str] = None,
        shuffle_mode: Optional[str] = None,
        volume: Optional[int] = None,
    ) -> int:
        """Update queue state (loop/shuffle/volume) for all tracks in a chat."""
        updates: dict = {}
        if loop_mode is not None:
            updates['loop_mode'] = loop_mode
        if shuffle_mode is not None:
            updates['shuffle_mode'] = shuffle_mode
        if volume is not None:
            updates['volume'] = volume

        if not updates:
            return 0

        stmt = (
            update(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status == TrackStatus.PENDING,
            )
            .values(**updates)
        )
        result = await self.session.execute(stmt)
        return result.rowcount

    async def reorder_positions(self, chat_id: int) -> None:
        """
        Reorder positions to be sequential (0, 1, 2, ...).

        Call this after removing tracks to fill gaps.
        """
        tracks = await self.get_pending(chat_id)
        for new_pos, track in enumerate(tracks):
            if track.position != new_pos:
                track.position = new_pos
        await self.session.flush()

    # ========================================
    # Delete operations
    # ========================================

    async def delete_by_chat(self, chat_id: int) -> int:
        """Delete all tracks for a chat."""
        stmt = delete(QueueTrack).where(QueueTrack.chat_id == chat_id)
        result = await self.session.execute(stmt)
        return result.rowcount

    async def delete_played(self, chat_id: int, keep: int = 50) -> int:
        """
        Delete old played tracks, keeping only the most recent `keep`.

        Useful for cleanup to prevent unbounded growth.
        """
        # Get IDs of tracks to keep
        stmt = (
            select(QueueTrack.id)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status.in_([TrackStatus.PLAYED, TrackStatus.SKIPPED, TrackStatus.FAILED]),
            )
            .order_by(QueueTrack.ended_at.desc())
            .limit(keep)
        )
        result = await self.session.execute(stmt)
        keep_ids = [row[0] for row in result.all()]

        if not keep_ids:
            # All played tracks can be deleted
            stmt = delete(QueueTrack).where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status.in_([TrackStatus.PLAYED, TrackStatus.SKIPPED, TrackStatus.FAILED]),
            )
        else:
            # Delete played tracks not in keep_ids
            stmt = delete(QueueTrack).where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status.in_([TrackStatus.PLAYED, TrackStatus.SKIPPED, TrackStatus.FAILED]),
                ~QueueTrack.id.in_(keep_ids),
            )

        result = await self.session.execute(stmt)
        return result.rowcount

    # ========================================
    # Stats
    # ========================================

    async def get_stats(self, chat_id: int) -> dict:
        """Get queue statistics for a chat."""
        total = await self.session.scalar(
            select(func.count())
            .select_from(QueueTrack)
            .where(QueueTrack.chat_id == chat_id)
        )
        pending = await self.session.scalar(
            select(func.count())
            .select_from(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status == TrackStatus.PENDING,
            )
        )
        played = await self.session.scalar(
            select(func.count())
            .select_from(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status == TrackStatus.PLAYED,
            )
        )
        failed = await self.session.scalar(
            select(func.count())
            .select_from(QueueTrack)
            .where(
                QueueTrack.chat_id == chat_id,
                QueueTrack.status == TrackStatus.FAILED,
            )
        )

        return {
            'total': total or 0,
            'pending': pending or 0,
            'played': played or 0,
            'failed': failed or 0,
        }
