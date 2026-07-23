"""
security_manager.py

SecurityManager — main orchestrator for security operations.

Responsibilities:
- Check permissions
- Manage roles (assign, revoke)
- Detect suspicious activity
- Enforce hierarchy rules
- Coordinate with AuditLogger for security events
- Track failed permission attempts

SOLID:
- Single Responsibility: orchestrates security checks
- Dependency Inversion: depends on PermissionChecker and UserRepository
"""

import asyncio
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Optional, Sequence

from bot.core.config import settings
from bot.core.database import async_session_factory
from bot.core.logger import logger
from bot.models.user import User, UserRole
from bot.repositories.user_repository import UserRepository
from bot.services.security.exceptions import (
    InsufficientHierarchyError,
    PermissionDeniedError,
    RoleAssignmentError,
    RoleNotFoundError,
    SelfModificationError,
    SuspiciousActivityError,
    UserBannedError,
    UserNotFoundError,
)
from bot.services.security.permission_checker import PermissionChecker
from bot.services.security.permissions import Permission
from bot.services.security.roles import (
    RoleDefinition,
    can_manage,
    get_assignable_roles,
    get_role,
)
from bot.services.user_service import UserService
from bot.utils.time_utils import utcnow


# ============================================
# Suspicious activity detection
# ============================================

class SuspiciousActivityTracker:
    """
    Tracks failed permission attempts per user.

    If a user has too many failed attempts in a time window,
    they are flagged for suspicious activity.
    """

    def __init__(
        self,
        max_failures: int = 10,
        window_seconds: int = 300,  # 5 minutes
    ) -> None:
        self._max_failures = max_failures
        self._window = timedelta(seconds=window_seconds)
        self._failures: dict[int, deque[datetime]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def record_failure(self, user_id: int) -> int:
        """
        Record a failed permission attempt.

        Returns:
            Number of failures in the current window
        """
        async with self._lock:
            now = utcnow()
            failures = self._failures[user_id]

            # Remove old entries
            cutoff = now - self._window
            while failures and failures[0] < cutoff:
                failures.popleft()

            failures.append(now)
            return len(failures)

    async def is_suspicious(self, user_id: int) -> bool:
        """Check if a user has too many failures."""
        async with self._lock:
            failures = self._failures.get(user_id, deque())
            cutoff = utcnow() - self._window
            recent = [f for f in failures if f >= cutoff]
            return len(recent) >= self._max_failures

    async def clear(self, user_id: int) -> None:
        """Clear failure history for a user."""
        async with self._lock:
            if user_id in self._failures:
                del self._failures[user_id]

    def get_stats(self) -> dict:
        """Get tracker statistics."""
        return {
            'tracked_users': len(self._failures),
            'max_failures': self._max_failures,
            'window_seconds': int(self._window.total_seconds()),
        }


# ============================================
# Security Manager
# ============================================

class SecurityManager:
    """
    Main security orchestrator.

    Usage:
        sm = SecurityManager()
        await sm.start()

        # Check permission
        await sm.require_permission(user_id, Permission.QUEUE_ADD)

        # Assign role
        await sm.assign_role(admin_id, target_user_id, UserRole.ADMIN)
    """

    def __init__(
        self,
        max_failure_attempts: int = 10,
        failure_window_seconds: int = 300,
    ) -> None:
        self._suspicious_tracker = SuspiciousActivityTracker(
            max_failures=max_failure_attempts,
            window_seconds=failure_window_seconds,
        )
        self._started = False

    # ========================================
    # Lifecycle
    # ========================================

    async def start(self) -> None:
        """Start the security manager."""
        if self._started:
            return
        self._started = True
        logger.info('SecurityManager started')

    async def stop(self) -> None:
        """Stop the security manager."""
        if not self._started:
            return
        self._started = False
        logger.info('SecurityManager stopped')

    # ========================================
    # Permission checks
    # ========================================

    async def has_permission(
        self,
        user_id: int,
        permission: Permission,
    ) -> bool:
        """Check if a user has a permission."""
        checker = await self._create_checker()
        return await checker.has_permission(user_id, permission)

    async def has_any_permission(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> bool:
        """Check if a user has any of the permissions."""
        checker = await self._create_checker()
        return await checker.has_any_permission(user_id, permissions)

    async def require_permission(
        self,
        user_id: int,
        permission: Permission,
    ) -> User:
        """
        Require a specific permission.

        Raises:
            UserNotFoundError, UserBannedError, PermissionDeniedError
        """
        checker = await self._create_checker()
        try:
            user = await checker.require_permission(user_id, permission)
            return user
        except (UserNotFoundError, UserBannedError):
            raise
        except PermissionDeniedError:
            # Track failed attempt
            failure_count = await self._suspicious_tracker.record_failure(user_id)
            if await self._suspicious_tracker.is_suspicious(user_id):
                logger.warning(
                    'Suspicious activity: too many permission failures',
                    user_id=user_id,
                    failures=failure_count,
                )
            raise

    async def require_any_permission(
        self,
        user_id: int,
        permissions: Sequence[Permission],
    ) -> User:
        """Require at least one of the specified permissions."""
        checker = await self._create_checker()
        try:
            return await checker.require_any_permission(user_id, permissions)
        except PermissionDeniedError:
            await self._suspicious_tracker.record_failure(user_id)
            raise

    async def get_user_permissions(self, user_id: int) -> frozenset[Permission]:
        """Get all permissions for a user."""
        checker = await self._create_checker()
        return await checker.get_user_permissions(user_id)

    async def get_user_role_definition(self, user_id: int) -> Optional[RoleDefinition]:
        """Get the role definition for a user."""
        checker = await self._create_checker()
        return await checker.get_user_role_definition(user_id)

    # ========================================
    # Role management
    # ========================================

    async def assign_role(
        self,
        manager_id: int,
        target_user_id: int,
        new_role: UserRole,
    ) -> User:
        """
        Assign a role to a user.

        Args:
            manager_id: Who is assigning the role
            target_user_id: Who is receiving the role
            new_role: The role to assign

        Returns:
            The updated User

        Raises:
            SelfModificationError: if manager tries to change their own role
            InsufficientHierarchyError: if manager can't manage target
            RoleAssignmentError: if role can't be assigned
        """
        # Can't modify yourself
        if manager_id == target_user_id:
            raise SelfModificationError(manager_id)

        async with async_session_factory() as session:
            user_service = UserService(session)

            manager = await user_service.get_user(manager_id)
            target = await user_service.get_user(target_user_id)

            if manager is None:
                raise UserNotFoundError(manager_id)
            if target is None:
                raise UserNotFoundError(target_user_id)

            # Check hierarchy
            if not can_manage(manager.role.value, new_role.value):
                raise InsufficientHierarchyError(manager_id, target_user_id)

            # Can't assign owner role
            if new_role == UserRole.OWNER:
                raise RoleAssignmentError(
                    target_user_id,
                    new_role.value,
                    'نقش مالک قابل اختصاص نیست',
                )

            # Can't demote someone with higher role
            if not can_manage(manager.role.value, target.role.value):
                raise InsufficientHierarchyError(manager_id, target_user_id)

            # Update role
            updated = await user_service.update_role(target_user_id, new_role)

            logger.info(
                'Role assigned',
                manager_id=manager_id,
                target_user_id=target_user_id,
                old_role=target.role.value,
                new_role=new_role.value,
            )

            return updated

    async def promote_to_admin(self, manager_id: int, target_user_id: int) -> User:
        """Promote a user to admin."""
        return await self.assign_role(manager_id, target_user_id, UserRole.ADMIN)

    async def demote_to_user(self, manager_id: int, target_user_id: int) -> User:
        """Demote an admin/moderator to regular user."""
        return await self.assign_role(manager_id, target_user_id, UserRole.USER)

    async def ban_user(self, manager_id: int, target_user_id: int) -> User:
        """Ban a user."""
        return await self.assign_role(manager_id, target_user_id, UserRole.BANNED)

    async def unban_user(self, manager_id: int, target_user_id: int) -> User:
        """Unban a user (set role back to USER)."""
        return await self.assign_role(manager_id, target_user_id, UserRole.USER)

    # ========================================
    # Hierarchy checks
    # ========================================

    async def can_manage_user(
        self,
        manager_id: int,
        target_id: int,
    ) -> bool:
        """Check if a manager can manage a target user."""
        checker = await self._create_checker()
        return await checker.can_manage_user(manager_id, target_id)

    # ========================================
    # Suspicious activity
    # ========================================

    async def is_suspicious(self, user_id: int) -> bool:
        """Check if a user is flagged for suspicious activity."""
        return await self._suspicious_tracker.is_suspicious(user_id)

    async def clear_suspicious_flag(self, user_id: int) -> None:
        """Clear the suspicious flag for a user."""
        await self._suspicious_tracker.clear(user_id)

    def get_security_stats(self) -> dict:
        """Get security statistics."""
        return {
            'suspicious_tracker': self._suspicious_tracker.get_stats(),
            'started': self._started,
        }

    # ========================================
    # Helper: get assignable roles
    # ========================================

    def get_assignable_roles(self) -> list[RoleDefinition]:
        """Get all roles that can be assigned to users."""
        return get_assignable_roles()

    # ========================================
    # Internal helpers
    # ========================================

    async def _create_checker(self) -> PermissionChecker:
        """Create a PermissionChecker with a fresh session."""
        session = async_session_factory()
        user_repo = UserRepository(session)
        return PermissionChecker(user_repo)
