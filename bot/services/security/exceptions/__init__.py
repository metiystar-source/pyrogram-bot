"""Security exceptions."""

from bot.services.security.exceptions.exceptions import (
    SecurityError,
    PermissionDeniedError,
    UserBannedError,
    UserNotFoundError,
    RoleNotFoundError,
    RoleAssignmentError,
    InsufficientHierarchyError,
    SelfModificationError,
    ProtectedRoleError,
    RateLimitExceededError,
    SuspiciousActivityError,
)

__all__ = [
    'SecurityError',
    'PermissionDeniedError',
    'UserBannedError',
    'UserNotFoundError',
    'RoleNotFoundError',
    'RoleAssignmentError',
    'InsufficientHierarchyError',
    'SelfModificationError',
    'ProtectedRoleError',
    'RateLimitExceededError',
    'SuspiciousActivityError',
]
