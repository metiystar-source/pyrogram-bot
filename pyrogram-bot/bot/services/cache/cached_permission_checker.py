"""
cached_permission_checker.py

Permission checker with Redis cache layer.

Caches permission check results to avoid hitting the database
on every command. TTL is short (60s) to ensure role changes
propagate quickly.

SOLID:
- Single Responsibility: checks permissions with caching
- Dependency Inversion: depends on CacheService and PermissionChecker
"""

from typing import Optional, Sequence

from bot.core.logger import logger
from bot.models.user import User
from bot.repositories.user_repository import UserRepository
from bot.services.cache.cache_service import get_cache_service
from bot.services.security.permission_checker import PermissionChecker
from bot.services.security.permissions import Permission


class CachedPermissionChecker(PermissionChecker):
    """
    Permission checker with Redis/in-memory cache.

    Caches:
    - has_permission results (TTL: 60s)
    - User role lookups (TTL: 120s)
    """

    def __init__(self, user_repository: UserRepository) -> None:
        super().__init__(user_repository)
        self._cache = get_cache_service()

    async def has_permission(
        self,
        user_id: int,
        permission: Permission,
    ) -> bool:
        """
        Check if a user has a permission (cached).

        1. Check cache → if hit, return
        2. If miss, query DB via parent
        3. Cache the result
        4. Return
        """
        # 1. Check cache
        cached = await self._cache.get_permission(user_id, permission.value)
        if cached is not None:
            logger.debug(
                'Permission cache hit',
                user_id=user_id,
                permission=permission.value,
                result=cached,
            )
            return cached

        # 2. Query DB
        logger.debug(
            'Permission cache miss',
            user_id=user_id,
            permission=permission.value,
        )
        result = await super().has_permission(user_id, permission)

        # 3. Cache the result
        await self._cache.set_permission(user_id, permission.value, result)

        return result

    async def has_any_permission(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> bool:
        """Check if a user has any of the specified permissions (cached)."""
        # Check each permission via cache
        for perm in permissions:
            if await self.has_permission(user_id, perm):
                return True
        return False

    async def has_all_permissions(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> bool:
        """Check if a user has all of the specified permissions (cached)."""
        for perm in permissions:
            if not await self.has_permission(user_id, perm):
                return False
        return True

    async def get_user_role_definition(self, user_id: int):
        """Get the role definition for a user (cached role lookup)."""
        from bot.services.security.roles import get_role

        # Check cached role
        cached_role = await self._cache.get_user_role(user_id)
        if cached_role is not None:
            return get_role(cached_role)

        # Query DB
        user = await self._get_user(user_id)
        if user is None:
            return None

        # Cache the role
        await self._cache.set_user_role(user_id, user.role.value)

        return get_role(user.role.value)
