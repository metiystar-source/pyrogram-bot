"""
log_services.py

High-level services for audit and event logging.

These services provide a convenient API for the rest of the bot
to record security events and system events.

SOLID:
- Single Responsibility: each service handles one log type
- Dependency Inversion: depend on repository abstractions
"""

import json
from datetime import datetime
from typing import Any, Optional, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.logger import logger
from bot.models.audit_log import AuditAction
from bot.models.event_log import EventCategory, EventLevel
from bot.repositories.audit_log_repository import AuditLogRepository
from bot.repositories.event_log_repository import EventLogRepository


class AuditLogService:
    """
    Service for recording security audit events.

    Usage:
        service = AuditLogService(session)
        await service.log_permission_denied(
            user_id=123,
            permission='queue_add',
            role='user',
            chat_id=456,
        )
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._repo = AuditLogRepository(session)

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
        metadata: Optional[dict] = None,
        ip_address: Optional[str] = None,
    ) -> None:
        """Log an audit event."""
        metadata_str = json.dumps(metadata, ensure_ascii=False) if metadata else None

        await self._repo.log(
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
            metadata=metadata_str,
            ip_address=ip_address,
        )
        await self.session.commit()

    # ========================================
    # Convenience methods
    # ========================================

    async def log_permission_granted(
        self,
        user_id: int,
        permission: str,
        role: str,
        chat_id: Optional[int] = None,
    ) -> None:
        """Log a successful permission check."""
        await self.log(
            AuditAction.PERMISSION_GRANTED,
            actor_user_id=user_id,
            actor_role=role,
            chat_id=chat_id,
            permission=permission,
            outcome='success',
        )

    async def log_permission_denied(
        self,
        user_id: int,
        permission: str,
        role: str,
        chat_id: Optional[int] = None,
    ) -> None:
        """Log a denied permission check."""
        await self.log(
            AuditAction.PERMISSION_DENIED,
            actor_user_id=user_id,
            actor_role=role,
            chat_id=chat_id,
            permission=permission,
            outcome='denied',
            reason=f'User with role {role} lacks permission {permission}',
        )

    async def log_role_assigned(
        self,
        manager_id: int,
        manager_name: str,
        target_id: int,
        target_name: str,
        new_role: str,
        old_role: Optional[str] = None,
        chat_id: Optional[int] = None,
    ) -> None:
        """Log a role assignment."""
        await self.log(
            AuditAction.ROLE_ASSIGNED,
            actor_user_id=manager_id,
            actor_name=manager_name,
            target_user_id=target_id,
            target_name=target_name,
            chat_id=chat_id,
            reason=f'Role changed from {old_role or "none"} to {new_role}',
            metadata={'old_role': old_role, 'new_role': new_role},
        )

    async def log_user_banned(
        self,
        manager_id: int,
        manager_name: str,
        target_id: int,
        target_name: str,
        reason: Optional[str] = None,
    ) -> None:
        """Log a user ban."""
        await self.log(
            AuditAction.USER_BANNED,
            actor_user_id=manager_id,
            actor_name=manager_name,
            target_user_id=target_id,
            target_name=target_name,
            reason=reason,
        )

    async def log_user_unbanned(
        self,
        manager_id: int,
        manager_name: str,
        target_id: int,
        target_name: str,
    ) -> None:
        """Log a user unban."""
        await self.log(
            AuditAction.USER_UNBANNED,
            actor_user_id=manager_id,
            actor_name=manager_name,
            target_user_id=target_id,
            target_name=target_name,
        )

    async def log_suspicious_activity(
        self,
        user_id: int,
        activity: str,
        metadata: Optional[dict] = None,
    ) -> None:
        """Log suspicious activity."""
        await self.log(
            AuditAction.SUSPICIOUS_ACTIVITY,
            actor_user_id=user_id,
            outcome='failure',
            reason=activity,
            metadata=metadata,
        )

    async def log_settings_changed(
        self,
        user_id: int,
        user_name: str,
        key: str,
        old_value: Any,
        new_value: Any,
    ) -> None:
        """Log a settings change."""
        await self.log(
            AuditAction.SETTINGS_CHANGED,
            actor_user_id=user_id,
            actor_name=user_name,
            reason=f'Setting {key} changed',
            metadata={
                'key': key,
                'old_value': str(old_value),
                'new_value': str(new_value),
            },
        )

    # ========================================
    # Query methods
    # ========================================

    async def get_recent(self, limit: int = 50) -> Sequence[dict]:
        """Get recent audit logs."""
        logs = await self._repo.get_recent(limit=limit)
        return [self._to_dict(log) for log in logs]

    async def get_by_actor(self, user_id: int, limit: int = 50) -> Sequence[dict]:
        """Get audit logs by actor."""
        logs = await self._repo.get_by_actor(user_id, limit=limit)
        return [self._to_dict(log) for log in logs]

    async def get_stats(self, days: int = 7) -> dict:
        """Get audit log statistics."""
        return await self._repo.get_stats(days=days)

    async def cleanup_old(self, days: int = 90) -> int:
        """Delete old audit logs."""
        count = await self._repo.delete_old(days=days)
        await self.session.commit()
        if count > 0:
            logger.info('Old audit logs cleaned up', count=count, days=days)
        return count

    @staticmethod
    def _to_dict(log) -> dict:
        """Convert an AuditLog to a dict."""
        return {
            'id': str(log.id),
            'action': log.action.value if log.action else None,
            'actor_user_id': log.actor_user_id,
            'actor_name': log.actor_name,
            'target_user_id': log.target_user_id,
            'target_name': log.target_name,
            'chat_id': log.chat_id,
            'outcome': log.outcome,
            'permission': log.permission,
            'reason': log.reason,
            'timestamp': log.timestamp.isoformat() if log.timestamp else None,
        }


class EventLogService:
    """
    Service for recording system events.

    Usage:
        service = EventLogService(session)
        await service.log_vc_event(
            event_type='vc_joined',
            chat_id=123,
            message='Bot joined voice chat',
        )
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._repo = EventLogRepository(session)

    async def log(
        self,
        category: EventCategory,
        event_type: str,
        message: str,
        *,
        level: EventLevel = EventLevel.INFO,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
        data: Optional[dict] = None,
        duration_seconds: Optional[float] = None,
        error_message: Optional[str] = None,
        error_stack: Optional[str] = None,
    ) -> None:
        """Log a system event."""
        data_str = json.dumps(data, ensure_ascii=False) if data else None

        await self._repo.log(
            category=category,
            event_type=event_type,
            message=message,
            level=level,
            chat_id=chat_id,
            user_id=user_id,
            data=data_str,
            duration_seconds=duration_seconds,
            error_message=error_message,
            error_stack=error_stack,
        )
        await self.session.commit()

    # ========================================
    # Convenience methods for voice chat events
    # ========================================

    async def log_vc_event(
        self,
        event_type: str,
        message: str,
        *,
        chat_id: Optional[int] = None,
        level: EventLevel = EventLevel.INFO,
        data: Optional[dict] = None,
    ) -> None:
        """Log a voice chat event."""
        await self.log(
            EventCategory.VOICE_CHAT,
            event_type,
            message,
            level=level,
            chat_id=chat_id,
            data=data,
        )

    # ========================================
    # Convenience methods for media player events
    # ========================================

    async def log_media_event(
        self,
        event_type: str,
        message: str,
        *,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
        level: EventLevel = EventLevel.INFO,
        duration_seconds: Optional[float] = None,
        data: Optional[dict] = None,
        error_message: Optional[str] = None,
    ) -> None:
        """Log a media player event."""
        await self.log(
            EventCategory.MEDIA_PLAYER,
            event_type,
            message,
            level=level,
            chat_id=chat_id,
            user_id=user_id,
            data=data,
            duration_seconds=duration_seconds,
            error_message=error_message,
        )

    # ========================================
    # Convenience methods for queue events
    # ========================================

    async def log_queue_event(
        self,
        event_type: str,
        message: str,
        *,
        chat_id: Optional[int] = None,
        user_id: Optional[int] = None,
        level: EventLevel = EventLevel.INFO,
        data: Optional[dict] = None,
    ) -> None:
        """Log a queue event."""
        await self.log(
            EventCategory.QUEUE,
            event_type,
            message,
            level=level,
            chat_id=chat_id,
            user_id=user_id,
            data=data,
        )

    # ========================================
    # Convenience methods for bot events
    # ========================================

    async def log_bot_event(
        self,
        event_type: str,
        message: str,
        *,
        level: EventLevel = EventLevel.INFO,
        data: Optional[dict] = None,
    ) -> None:
        """Log a bot lifecycle event."""
        await self.log(
            EventCategory.BOT,
            event_type,
            message,
            level=level,
            data=data,
        )

    # ========================================
    # Query methods
    # ========================================

    async def get_recent(self, limit: int = 100) -> Sequence[dict]:
        """Get recent events."""
        events = await self._repo.get_recent(limit=limit)
        return [self._to_dict(e) for e in events]

    async def get_errors(self, limit: int = 50) -> Sequence[dict]:
        """Get error events."""
        events = await self._repo.get_errors(limit=limit)
        return [self._to_dict(e) for e in events]

    async def get_by_category(self, category: EventCategory, limit: int = 50) -> Sequence[dict]:
        """Get events by category."""
        events = await self._repo.get_by_category(category, limit=limit)
        return [self._to_dict(e) for e in events]

    async def get_stats(self, days: int = 7) -> dict:
        """Get event log statistics."""
        return await self._repo.get_stats(days=days)

    async def cleanup_old(self, days: int = 30) -> int:
        """Delete old event logs."""
        count = await self._repo.delete_old(days=days)
        await self.session.commit()
        if count > 0:
            logger.info('Old event logs cleaned up', count=count, days=days)
        return count

    async def cleanup_debug_logs(self) -> int:
        """Delete all DEBUG level logs."""
        count = await self._repo.delete_debug_logs()
        await self.session.commit()
        if count > 0:
            logger.info('Debug event logs cleaned up', count=count)
        return count

    @staticmethod
    def _to_dict(event) -> dict:
        """Convert an EventLog to a dict."""
        return {
            'id': str(event.id),
            'category': event.category.value if event.category else None,
            'event_type': event.event_type,
            'level': event.level.value if event.level else None,
            'chat_id': event.chat_id,
            'user_id': event.user_id,
            'message': event.message,
            'data': event.data,
            'duration_seconds': event.duration_seconds,
            'error_message': event.error_message,
            'timestamp': event.timestamp.isoformat() if event.timestamp else None,
        }
