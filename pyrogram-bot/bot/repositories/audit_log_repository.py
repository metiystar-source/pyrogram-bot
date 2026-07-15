"""
audit_log_repository.py

Repository for AuditLog model.

Provides operations to record and query security audit events.

SOLID:
- Single Responsibility: only persists audit logs
"""

from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from bot.models.audit_log import AuditLog, AuditAction
from bot.repositories.base import BaseRepository
from bot.utils.time_utils import utcnow


class AuditLogRepository(BaseRepository[AuditLog]):
    """Repository for AuditLog model."""

    model = AuditLog

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    # ========================================
    # Create operations
    # ========================================

    async def log(
        self,
        action: AuditAction,
        *,
        actor_user_id: Optional[int] = None,
        actor_name: Optional[str] = None,
        actor_role: Optional[str] = None,
        target_user_id: Optional[int] = None,
        target_name: Optional[str] = None,
        chat_id: Optional[int] = None,
        outcome: str = 'success',
        permission: Optional[str] = None,
        reason: Optional[str] = None,
        metadata: Optional[str] = None,
        ip_address: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> AuditLog:
        """
        Create an audit log entry.

        Args:
            action: What action was performed
            actor_user_id: Who performed the action
            target_user_id: Who was the target (if any)
            chat_id: Where the action occurred
            outcome: 'success', 'failure', or 'denied'
            permission: Permission that was checked (if applicable)
            reason: Human-readable reason
            metadata: Additional data (JSON string) — stored in 'extra_data' column
            ip_address: IP address (if available)
            timestamp: When the action occurred (defaults to now)
        """
        return await self.create(
            action=action,
            actor_user_id=actor_user_id,
            actor_name=actor_name,
            actor_role=actor_role,
            target_user_id=target_user_id,
            target_name=target_name,
            chat_id=chat_id,
            outcome=outcome,
            permission=permission,
            reason=reason,
            extra_data=metadata,  # Map to extra_data column
            ip_address=ip_address,
            timestamp=timestamp or utcnow(),
        )

    # ========================================
    # Query operations
    # ========================================

    async def get_by_actor(
        self,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """Get audit logs by actor (who performed the action)."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.actor_user_id == user_id)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_target(
        self,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """Get audit logs by target (who was the target of the action)."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.target_user_id == user_id)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_action(
        self,
        action: AuditAction,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """Get audit logs by action type."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.action == action)
            .order_by(AuditLog.timestamp.desc())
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
    ) -> Sequence[AuditLog]:
        """Get audit logs for a chat."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.chat_id == chat_id)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_recent(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """Get recent audit logs across all users/chats."""
        stmt = (
            select(AuditLog)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_denied_actions(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[AuditLog]:
        """Get audit logs for denied actions (permission failures)."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.outcome == 'denied')
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_suspicious_activity(
        self,
        limit: int = 50,
    ) -> Sequence[AuditLog]:
        """Get logs of suspicious activity."""
        stmt = (
            select(AuditLog)
            .where(AuditLog.action == AuditAction.SUSPICIOUS_ACTIVITY)
            .order_by(AuditLog.timestamp.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    # ========================================
    # Cleanup operations
    # ========================================

    async def delete_old(self, days: int = 90) -> int:
        """
        Delete audit logs older than N days.

        Returns the number of deleted rows.
        """
        cutoff = utcnow().replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        from datetime import timedelta
        cutoff = cutoff - timedelta(days=days)

        stmt = delete(AuditLog).where(AuditLog.timestamp < cutoff)
        result = await self.session.execute(stmt)
        return result.rowcount

    # ========================================
    # Stats
    # ========================================

    async def get_stats(self, days: int = 7) -> dict:
        """Get audit log statistics for the last N days."""
        from datetime import timedelta
        cutoff = utcnow() - timedelta(days=days)

        total = await self.session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(AuditLog.timestamp >= cutoff)
        )
        denied = await self.session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(
                AuditLog.timestamp >= cutoff,
                AuditLog.outcome == 'denied',
            )
        )
        suspicious = await self.session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(
                AuditLog.timestamp >= cutoff,
                AuditLog.action == AuditAction.SUSPICIOUS_ACTIVITY,
            )
        )
        bans = await self.session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(
                AuditLog.timestamp >= cutoff,
                AuditLog.action == AuditAction.USER_BANNED,
            )
        )

        return {
            'days': days,
            'total': total or 0,
            'denied': denied or 0,
            'suspicious': suspicious or 0,
            'bans': bans or 0,
        }
