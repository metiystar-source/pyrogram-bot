"""
Security system package.

Public API:
    SecurityManager — main orchestrator
    PermissionChecker — check user permissions
    Permission — granular permission enum
    RoleDefinition, get_role — role definitions
    permission_filter, any_permission_filter — Pyrogram filters
"""

from bot.services.security.security_manager import SecurityManager, SuspiciousActivityTracker
from bot.services.security.permission_checker import PermissionChecker
from bot.services.security.permissions import (
    Permission,
    ALL_PERMISSIONS,
    MEDIA_PERMISSIONS,
    QUEUE_PERMISSIONS,
    VOICE_CHAT_PERMISSIONS,
    USER_MANAGEMENT_PERMISSIONS,
    BOT_MANAGEMENT_PERMISSIONS,
    get_permissions_by_category,
)
from bot.services.security.roles import (
    RoleDefinition,
    ROLE_OWNER,
    ROLE_ADMIN,
    ROLE_MODERATOR,
    ROLE_PREMIUM,
    ROLE_USER,
    ROLE_BANNED,
    BUILTIN_ROLES,
    ROLE_HIERARCHY,
    get_role,
    get_role_by_level,
    get_roles_above_level,
    get_assignable_roles,
    is_higher_or_equal,
    can_manage,
)
from bot.services.security.permission_filters import (
    permission_filter,
    any_permission_filter,
    admin_filter,
    owner_filter,
    not_banned_filter,
)
from bot.services.security.exceptions import (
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
    # Manager
    'SecurityManager',
    'SuspiciousActivityTracker',
    # Checker
    'PermissionChecker',
    # Permissions
    'Permission',
    'ALL_PERMISSIONS',
    'MEDIA_PERMISSIONS',
    'QUEUE_PERMISSIONS',
    'VOICE_CHAT_PERMISSIONS',
    'USER_MANAGEMENT_PERMISSIONS',
    'BOT_MANAGEMENT_PERMISSIONS',
    'get_permissions_by_category',
    # Roles
    'RoleDefinition',
    'ROLE_OWNER',
    'ROLE_ADMIN',
    'ROLE_MODERATOR',
    'ROLE_PREMIUM',
    'ROLE_USER',
    'ROLE_BANNED',
    'BUILTIN_ROLES',
    'ROLE_HIERARCHY',
    'get_role',
    'get_role_by_level',
    'get_roles_above_level',
    'get_assignable_roles',
    'is_higher_or_equal',
    'can_manage',
    # Filters
    'permission_filter',
    'any_permission_filter',
    'admin_filter',
    'owner_filter',
    'not_banned_filter',
    # Exceptions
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
