"""
event_log_repository.py

Repository for EventLog model.

Provides operations to record and query system events.

SOLID:
- Single Responsibility: only persists event logs
"""

from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.event_log import EventLog, EventCategory, EventLevel
from bot.repositories.base import BaseRepository
from bot.utils.time_utils import utcnow


class EventLogRepository(BaseRepository[EventLog]):
    """Repository for EventLog model."""

    model = EventLog

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ========================================
    # Create operations
    # ========================================

    async def log(
        self,
        category: EventCategory,
        event_type: str,
        message: str,
        *,
        level: EventLevel = EventLevel.INFO,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
        data: Optional[str] = None,
        duration_seconds: Optional[float] = None,
        error_message: Optional[str] = None,
        error_stack: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> EventLog:
        """
        Create an event log entry.

        Args:
            category: Event category (voice_chat, media_player, etc.)
            event_type: Specific event type (e.g. "vc_joined")
            message: Human-readable message
            level: Severity level (INFO, WARNING, ERROR, etc.)
            chat_id: Chat where the event occurred
            user_id: User who triggered the event
            data: Structured data (JSON string)
            duration_seconds: How long the operation took
            error_message: Error details (if level is ERROR/CRITICAL)
            error_stack: Stack trace (if available)
            timestamp: When the event occurred (defaults to now)
        """
        return await self.create(
            category=category,
            event_type=event_type,
            message=message,
            level=level,
            chat_id=chat_id,
            user_id=user_id,
            data=data,
            duration_seconds=duration_seconds,
            error_message=error_message,
            error_stack=error_stack,
            timestamp=timestamp or utcnow(),
        )

    # ========================================
    # Query operations
    # ========================================

    async def get_recent(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[EventLog]:
        """Get recent events across all categories."""
        stmt = (
            select(EventLog)
            .order_by(EventLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_category(
        self,
        category: EventCategory,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[EventLog]:
        """Get events by category."""
        stmt = (
            select(EventLog)
            .where(EventLog.category == category)
            .order_by(EventLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_type(
        self,
        event_type: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[EventLog]:
        """Get events by type."""
        stmt = (
            select(EventLog)
            .where(EventLog.event_type == event_type)
            .order_by(EventLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_chat(
        self,
        chat_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[EventLog]:
        """Get events for a chat."""
        stmt = (
            select(EventLog)
            .where(EventLog.chat_id == chat_id)
            .order_by(EventLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_errors(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[EventLog]:
        """Get error and critical events."""
        stmt = (
            select(EventLog)
            .where(EventLog.level.in_([EventLevel.ERROR, EventLevel.CRITICAL]))
            .order_by(EventLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_level(
        self,
        level: EventLevel,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[EventLog]:
        """Get events by level."""
        stmt = (
            select(EventLog)
            .where(EventLog.level == level)
            .order_by(EventLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    # ========================================
    # Cleanup operations
    # ========================================

    async def delete_old(self, days: int = 30) -> int:
        """
        Delete event logs older than N days.

        Returns the number of deleted rows.
        """
        from datetime import timedelta
        cutoff = utcnow() - timedelta(days=days)

        stmt = delete(EventLog).where(EventLog.timestamp < cutoff)
        result = await self.session.execute(stmt)
        return result.rowcount

    async def delete_debug_logs(self) -> int:
        """Delete all DEBUG level logs (to save space)."""
        stmt = delete(EventLog).where(EventLog.level == EventLevel.DEBUG)
        result = await self.session.execute(stmt)
        return result.rowcount

    # ========================================
    # Stats
    # ========================================

    async def get_stats(self, days: int = 7) -> dict:
        """Get event log statistics for the last N days."""
        from datetime import timedelta
        cutoff = utcnow() - timedelta(days=days)

        total = await self.session.scalar(
            select(func.count())
            .select_from(EventLog)
            .where(EventLog.timestamp >= cutoff)
        )
        errors = await self.session.scalar(
            select(func.count())
            .select_from(EventLog)
            .where(
                EventLog.timestamp >= cutoff,
                EventLog.level.in_([EventLevel.ERROR, EventLevel.CRITICAL]),
            )
        )
        warnings = await self.session.scalar(
            select(func.count())
            .select_from(EventLog)
            .where(
                EventLog.timestamp >= cutoff,
                EventLog.level == EventLevel.WARNING,
            )
        )

        # Count by category
        category_counts: dict[str, int] = {}
        stmt = (
            select(EventLog.category, func.count())
            .where(EventLog.timestamp >= cutoff)
            .group_by(EventLog.category)
        )
        result = await self.session.execute(stmt)
        for row in result.all():
            cat = row[0]
            count = row[1]
            if cat is not None:
                category_counts[cat.value if hasattr(cat, 'value') else str(cat)] = count

        return {
            'days': days,
            'total': total or 0,
            'errors': errors or 0,
            'warnings': warnings or 0,
            'by_category': category_counts,
        }
