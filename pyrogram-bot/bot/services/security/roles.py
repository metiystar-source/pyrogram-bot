"""
roles.py

Role definitions with permission sets.

Each role grants a specific set of permissions.
Roles follow a hierarchy: OWNER > ADMIN > MODERATOR > USER > BANNED

SOLID:
- Single Responsibility: defines roles and their permissions
- Open/Closed: new roles can be added without modifying existing ones
"""

from dataclasses import dataclass, field
from typing import FrozenSet, Optional

from bot.services.security.permissions import (
    Permission,
    ALL_PERMISSIONS,
    MEDIA_PERMISSIONS,
    QUEUE_PERMISSIONS,
    VOICE_CHAT_PERMISSIONS,
    USER_MANAGEMENT_PERMISSIONS,
    BOT_MANAGEMENT_PERMISSIONS,
)


# ============================================
# Role definitions
# ============================================

@dataclass(frozen=True)
class RoleDefinition:
    """
    Definition of a role.

    Attributes:
        name: Role identifier (matches UserRole enum value)
        label_fa: Persian display name
        permissions: Set of permissions granted by this role
        level: Hierarchy level (higher = more powerful)
        is_assignable: Can this role be assigned to users?
        is_protected: Can permissions be modified?
    """

    name: str
    label_fa: str
    permissions: FrozenSet[Permission]
    level: int  # Higher = more powerful
    is_assignable: bool = True
    is_protected: bool = True  # Protected roles can't have perms modified
    icon: str = '👤'

    def has_permission(self, permission: Permission) -> bool:
        """Check if this role grants a specific permission."""
        return permission in self.permissions

    def has_any_permission(self, permissions: FrozenSet[Permission]) -> bool:
        """Check if this role grants any of the specified permissions."""
        return bool(self.permissions & permissions)

    def has_all_permissions(self, permissions: FrozenSet[Permission]) -> bool:
        """Check if this role grants all of the specified permissions."""
        return permissions.issubset(self.permissions)


# ============================================
# Built-in Roles
# ============================================

# OWNER: All permissions, highest level, not assignable
ROLE_OWNER = RoleDefinition(
    name='owner',
    label_fa='👑 مالک',
    permissions=ALL_PERMISSIONS,
    level=100,
    is_assignable=False,  # Can't assign owner role manually
    is_protected=True,
    icon='👑',
)

# ADMIN: Full management permissions
ROLE_ADMIN = RoleDefinition(
    name='admin',
    label_fa='🔧 ادمین',
    permissions=frozenset({
        Permission.USE_BOT,
        Permission.VIEW_STATUS,
        *MEDIA_PERMISSIONS,
        *QUEUE_PERMISSIONS,
        *VOICE_CHAT_PERMISSIONS,
        *USER_MANAGEMENT_PERMISSIONS,
        Permission.VIEW_STATS,
        Permission.BROADCAST,
    }),
    level=80,
    is_assignable=True,
    is_protected=True,
    icon='🔧',
)

# MODERATOR: Can manage queues and voice chat, but not users
ROLE_MODERATOR = RoleDefinition(
    name='moderator',
    label_fa='🛡️ ناظر',
    permissions=frozenset({
        Permission.USE_BOT,
        Permission.VIEW_STATUS,
        *MEDIA_PERMISSIONS,
        *QUEUE_PERMISSIONS,
        *VOICE_CHAT_PERMISSIONS,
        Permission.VIEW_USERS,
        Permission.VIEW_STATS,
    }),
    level=50,
    is_assignable=True,
    is_protected=True,
    icon='🛡️',
)

# PREMIUM: Can use all media features, but no management
ROLE_PREMIUM = RoleDefinition(
    name='premium',
    label_fa='⭐ ویژه',
    permissions=frozenset({
        Permission.USE_BOT,
        Permission.VIEW_STATUS,
        *MEDIA_PERMISSIONS,
        *QUEUE_PERMISSIONS,
        *VOICE_CHAT_PERMISSIONS,
    }),
    level=20,
    is_assignable=True,
    is_protected=True,
    icon='⭐',
)

# USER: Basic usage (view status only, no media control)
ROLE_USER = RoleDefinition(
    name='user',
    label_fa='👤 کاربر',
    permissions=frozenset({
        Permission.USE_BOT,
        Permission.VIEW_STATUS,
    }),
    level=10,
    is_assignable=True,
    is_protected=True,
    icon='👤',
)

# BANNED: No permissions at all
ROLE_BANNED = RoleDefinition(
    name='banned',
    label_fa='🚫 مسدود',
    permissions=frozenset(),  # No permissions
    level=0,
    is_assignable=True,
    is_protected=True,
    icon='🚫',
)


# ============================================
# Role Registry
# ============================================

# All built-in roles, ordered by level (highest first)
BUILTIN_ROLES: dict[str, RoleDefinition] = {
    'owner': ROLE_OWNER,
    'admin': ROLE_ADMIN,
    'moderator': ROLE_MODERATOR,
    'premium': ROLE_PREMIUM,
    'user': ROLE_USER,
    'banned': ROLE_BANNED,
}

# Role hierarchy (ordered by level descending)
ROLE_HIERARCHY: list[RoleDefinition] = [
    ROLE_OWNER,
    ROLE_ADMIN,
    ROLE_MODERATOR,
    ROLE_PREMIUM,
    ROLE_USER,
    ROLE_BANNED,
]


def get_role(name: str) -> Optional[RoleDefinition]:
    """Get a role definition by name."""
    return BUILTIN_ROLES.get(name.lower())


def get_role_by_level(level: int) -> Optional[RoleDefinition]:
    """Get the role with the highest level that is <= the given level."""
    for role in ROLE_HIERARCHY:
        if role.level <= level:
            return role
    return ROLE_BANNED


def get_roles_above_level(level: int) -> list[RoleDefinition]:
    """Get all roles with a level higher than the given value."""
    return [r for r in ROLE_HIERARCHY if r.level > level]


def get_assignable_roles() -> list[RoleDefinition]:
    """Get all roles that can be assigned to users."""
    return [r for r in ROLE_HIERARCHY if r.is_assignable and r.name != 'banned']


def is_higher_or_equal(role_a: str, role_b: str) -> bool:
    """
    Check if role_a is higher or equal to role_b in the hierarchy.

    Used to prevent users from managing users with equal/higher roles.
    """
    a = get_role(role_a)
    b = get_role(role_b)
    if not a or not b:
        return False
    return a.level >= b.level


def can_manage(manager_role: str, target_role: str) -> bool:
    """
    Check if a manager role can manage a target role.

    Rules:
    - Owner can manage everyone
    - Admin can manage moderator, premium, user, banned
    - Moderator can manage premium, user, banned
    - Others cannot manage anyone
    """
    manager = get_role(manager_role)
    target = get_role(target_role)

    if not manager or not target:
        return False

    # Banned can't manage anyone
    if manager.level == 0:
        return False

    # Can only manage users with strictly lower level
    return manager.level > target.level
