"""
audit_log.py

Audit log for security events.

Stores a record of every security-relevant action:
- Permission checks (success/failure)
- Role changes
- User bans/unbans
- Suspicious activity
- Admin actions

SOLID:
- Single Responsibility: stores audit trail
"""

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column

from bot.models.base import BaseModel


class AuditAction(str, enum.Enum):
    """Types of auditable actions."""

    # Authentication
    LOGIN_SUCCESS = 'login_success'
    LOGIN_FAILURE = 'login_failure'

    # Permission checks
    PERMISSION_GRANTED = 'permission_granted'
    PERMISSION_DENIED = 'permission_denied'

    # Role management
    ROLE_ASSIGNED = 'role_assigned'
    ROLE_REVOKED = 'role_revoked'
    USER_PROMOTED = 'user_promoted'
    USER_DEMOTED = 'user_demoted'

    # User management
    USER_BANNED = 'user_banned'
    USER_UNBANNED = 'user_unbanned'
    USER_BLOCKED = 'user_blocked'  # Blocked by middleware

    # Security
    SUSPICIOUS_ACTIVITY = 'suspicious_activity'
    RATE_LIMIT_EXCEEDED = 'rate_limit_exceeded'

    # Bot management
    BOT_STARTED = 'bot_started'
    BOT_STOPPED = 'bot_stopped'
    SETTINGS_CHANGED = 'settings_changed'

    def __str__(self) -> str:
        return self.value


class AuditLog(BaseModel):
    """
    Audit log entry for security-relevant actions.
    """

    __tablename__ = 'audit_logs'

    # What action was performed
    action: Mapped[AuditAction] = mapped_column(
        Enum(AuditAction, name='audit_action', values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True,
    )

    # Who performed the action
    actor_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Actor's display name (for logging without joins)
    actor_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    # Actor's role at time of action
    actor_role: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )

    # Who was the target of the action (if any)
    target_user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Target's display name
    target_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    # Chat where the action occurred
    chat_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        index=True,
    )

    # Outcome: success / failure / denied
    outcome: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default='success',
    )

    # Permission that was checked (if action is PERMISSION_*)
    permission: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # Human-readable reason or description
    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Additional metadata (JSON string) — renamed from 'metadata' (reserved by SQLAlchemy)
    extra_data: Mapped[Optional[str]] = mapped_column(
        'metadata',
        Text,
        nullable=True,
    )

    # IP address (if available)
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45),  # IPv6 max length
        nullable=True,
    )

    # When the action occurred
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    __table_args__ = (
        Index('ix_audit_logs_action_timestamp', 'action', 'timestamp'),
        Index('ix_audit_logs_actor_action', 'actor_user_id', 'action'),
        Index('ix_audit_logs_target_action', 'target_user_id', 'action'),
    )

    def __repr__(self) -> str:
        return (
            f'<AuditLog(action={self.action}, '
            f'actor={self.actor_user_id}, '
            f'outcome={self.outcome})>'
        )
