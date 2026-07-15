"""
Models package.

All SQLAlchemy models inherit from BaseModel.
"""

from bot.models.base import BaseModel
from bot.models.user import User, UserRole
from bot.models.setting import Setting
from bot.models.queue_track import QueueTrack, TrackStatus
from bot.models.audit_log import AuditLog, AuditAction
from bot.models.event_log import EventLog, EventCategory, EventLevel

__all__ = [
    'BaseModel',
    # User
    'User',
    'UserRole',
    # Settings
    'Setting',
    # Queue
    'QueueTrack',
    'TrackStatus',
    # Audit
    'AuditLog',
    'AuditAction',
    # Events
    'EventLog',
    'EventCategory',
    'EventLevel',
]
