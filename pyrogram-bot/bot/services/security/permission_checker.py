"""
permission_checker.py

Checks whether a user has a required permission.

Logic:
1. Get the user's role from the database
2. Look up the role definition
3. Check if the role grants the required permission
4. Owner always passes (has all permissions)
5. Banned users always fail (no permissions)

SOLID:
- Single Responsibility: only checks permissions
- Dependency Inversion: depends on UserRepository abstraction
"""

from typing import Optional, Sequence

from bot.core.logger import logger
from bot.models.user import User, UserRole
from bot.repositories.user_repository import UserRepository
from bot.services.security.exceptions import (
    PermissionDeniedError,
    UserBannedError,
    UserNotFoundError,
)
from bot.services.security.permissions import Permission
from bot.services.security.roles import RoleDefinition, get_role


class PermissionChecker:
    """
    Checks user permissions against role definitions.

    Usage:
        checker = PermissionChecker(user_repository)
        has_perm = await checker.has_permission(user_id, Permission.QUEUE_ADD)
        # Or throw:
        await checker.require_permission(user_id, Permission.QUEUE_ADD)
    """

    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repo = user_repository

    async def has_permission(
        self,
        user_id: int,
        permission: Permission,
    ) -> bool:
        """
        Check if a user has a specific permission.

        Returns:
            True if the user has the permission (or is owner)
        """
        user = await self._get_user(user_id)
        if user is None:
            return False

        if user.is_banned:
            return False

        role_def = get_role(user.role.value)
        if role_def is None:
            return False

        return role_def.has_permission(permission)

    async def has_any_permission(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> bool:
        """Check if a user has any of the specified permissions."""
        user = await self._get_user(user_id)
        if user is None:
            return False

        if user.is_banned:
            return False

        role_def = get_role(user.role.value)
        if role_def is None:
            return False

        perm_set = frozenset(permissions)
        return role_def.has_any_permission(perm_set)

    async def has_all_permissions(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> bool:
        """Check if a user has all of the specified permissions."""
        user = await self._get_user(user_id)
        if user is None:
            return False

        if user.is_banned:
            return False

        role_def = get_role(user.role.value)
        if role_def is None:
            return False

        perm_set = frozenset(permissions)
        return role_def.has_all_permissions(perm_set)

    async def require_permission(
        self,
        user_id: int,
        permission: Permission,
    ) -> User:
        """
        Require a specific permission.

        Returns:
            The User object if they have the permission

        Raises:
            UserNotFoundError: if user doesn't exist
            UserBannedError: if user is banned
            PermissionDeniedError: if user lacks the permission
        """
        user = await self._get_user(user_id)
        if user is None:
            raise UserNotFoundError(user_id)

        if user.is_banned:
            raise UserBannedError(user_id)

        role_def = get_role(user.role.value)
        if role_def is None:
            raise PermissionDeniedError(user_id, permission.value, user.role.value)

        if not role_def.has_permission(permission):
            logger.warning(
                'Permission denied',
                user_id=user_id,
                permission=permission.value,
                role=user.role.value,
            )
            raise PermissionDeniedError(user_id, permission.value, user.role.value)

        return user

    async def require_any_permission(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> User:
        """
        Require at least one of the specified permissions.

        Raises:
            PermissionDeniedError: if user has none of the permissions
        """
        user = await self._get_user(user_id)
        if user is None:
            raise UserNotFoundError(user_id)

        if user.is_banned:
            raise UserBannedError(user_id)

        role_def = get_role(user.role.value)
        if role_def is None:
            raise PermissionDeniedError(user_id, 'any', user.role.value)

        perm_set = frozenset(permissions)
        if not role_def.has_any_permission(perm_set):
            raise PermissionDeniedError(user_id, 'any', user.role.value)

        return user

    async def get_user_permissions(self, user_id: int) -> frozenset[Permission]:
        """
        Get all permissions for a user.

        Returns:
            Frozen set of permissions (empty if user not found or banned)
        """
        user = await self._get_user(user_id)
        if user is None:
            return frozenset()

        if user.is_banned:
            return frozenset()

        role_def = get_role(user.role.value)
        if role_def is None:
            return frozenset()

        return role_def.permissions

    async def get_user_role_definition(self, user_id: int) -> Optional[RoleDefinition]:
        """Get the role definition for a user."""
        user = await self._get_user(user_id)
        if user is None:
            return None
        return get_role(user.role.value)

    async def can_manage_user(
        self,
        manager_id: int,
        target_id: int,
    ) -> bool:
        """
        Check if a manager can manage a target user.

        Rules:
        - Can't manage yourself
        - Manager must have higher role level than target
        - Owner can manage everyone
        """
        if manager_id == target_id:
            return False

        manager = await self._get_user(manager_id)
        target = await self._get_user(target_id)

        if manager is None or target is None:
            return False

        from bot.services.security.roles import can_manage
        return can_manage(manager.role.value, target.role.value)

    async def _get_user(self, user_id: int) -> Optional[User]:
        """Get a user by Telegram ID."""
        return await self._user_repo.get_by_telegram_id(user_id)
