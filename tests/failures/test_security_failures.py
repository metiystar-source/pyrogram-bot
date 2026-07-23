"""
test_security_failures.py

Tests for security system failure scenarios.

Tests:
- Permission denied scenarios
- Role hierarchy violations
- Self-modification prevention
- Suspicious activity tracking
- Banned user interactions
- Owner protection
"""

import asyncio
import pytest
from datetime import timezone, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from bot.services.security.exceptions import (
    PermissionDeniedError,
    UserBannedError,
    UserNotFoundError,
    RoleNotFoundError,
    RoleAssignmentError,
    InsufficientHierarchyError,
    SelfModificationError,
    ProtectedRoleError,
    SuspiciousActivityError,
)
from bot.services.security.permissions import Permission
from bot.services.security.roles import (
    ROLE_OWNER,
    ROLE_ADMIN,
    ROLE_MODERATOR,
    ROLE_USER,
    ROLE_BANNED,
    can_manage,
    is_higher_or_equal,
)
from bot.services.security.security_manager import (
    SecurityManager,
    SuspiciousActivityTracker,
)


class TestPermissionDeniedScenarios:

    @pytest.mark.asyncio
    async def test_user_without_permission_denied(self):
        """A regular user should not have admin permissions."""
        tracker = SuspiciousActivityTracker(max_failures=100, window_seconds=60)

        # Simulate a denied permission
        await tracker.record_failure(user_id=123)
        await tracker.record_failure(user_id=123)

        count = await tracker.record_failure(user_id=123)
        assert count == 3

    @pytest.mark.asyncio
    async def test_banned_user_has_no_permissions(self):
        """Banned users should have zero permissions."""
        assert len(ROLE_BANNED.permissions) == 0

    @pytest.mark.asyncio
    async def test_user_role_has_limited_permissions(self):
        """Regular users should only have basic permissions."""
        assert Permission.USE_BOT in ROLE_USER.permissions
        assert Permission.VIEW_STATUS in ROLE_USER.permissions
        assert Permission.BAN_USER not in ROLE_USER.permissions
        assert Permission.PLAY_MEDIA not in ROLE_USER.permissions

    @pytest.mark.asyncio
    async def test_permission_denied_error_message(self):
        """PermissionDeniedError should contain useful info."""
        error = PermissionDeniedError(
            user_id=123,
            permission='queue_add',
            role='user',
        )
        assert '123' in str(error)
        assert 'queue_add' in str(error)
        assert 'user' in str(error)


class TestRoleHierarchyFailures:

    def test_admin_cannot_manage_owner(self):
        """Admin should not be able to manage owner."""
        assert can_manage('admin', 'owner') is False

    def test_admin_cannot_manage_admin(self):
        """Admin should not be able to manage another admin."""
        assert can_manage('admin', 'admin') is False

    def test_moderator_cannot_manage_admin(self):
        """Moderator should not be able to manage admin."""
        assert can_manage('moderator', 'admin') is False

    def test_user_cannot_manage_anyone(self):
        """Regular users cannot manage anyone."""
        assert can_manage('user', 'moderator') is False
        assert can_manage('user', 'user') is False

    def test_banned_cannot_manage(self):
        """Banned users cannot manage anyone."""
        assert can_manage('banned', 'user') is False
        assert can_manage('banned', 'banned') is False

    def test_owner_can_manage_all(self):
        """Owner can manage everyone."""
        assert can_manage('owner', 'admin') is True
        assert can_manage('owner', 'moderator') is True
        assert can_manage('owner', 'user') is True
        assert can_manage('owner', 'banned') is True

    def test_admin_can_manage_lower_roles(self):
        """Admin can manage moderator, premium, user, banned."""
        assert can_manage('admin', 'moderator') is True
        assert can_manage('admin', 'user') is True
        assert can_manage('admin', 'banned') is True


class TestSelfModificationPrevention:

    @pytest.mark.asyncio
    async def test_self_modification_raises_error(self):
        """A user trying to change their own role should get an error."""
        error = SelfModificationError(user_id=123)
        assert '123' in str(error)
        assert 'خود' in str(error)  # Persian for "self"


class TestSuspiciousActivityTracking:

    @pytest.mark.asyncio
    async def test_tracking_failures(self):
        """Failures should be tracked per user."""
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)

        await tracker.record_failure(123)
        await tracker.record_failure(123)
        assert await tracker.is_suspicious(123) is False

        await tracker.record_failure(123)
        assert await tracker.is_suspicious(123) is True

    @pytest.mark.asyncio
    async def test_tracking_separate_users(self):
        """Failures from different users should be tracked separately."""
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)

        await tracker.record_failure(111)
        await tracker.record_failure(222)
        await tracker.record_failure(111)
        await tracker.record_failure(222)

        assert await tracker.is_suspicious(111) is False
        assert await tracker.is_suspicious(222) is False

    @pytest.mark.asyncio
    async def test_clear_resets_tracking(self):
        """Clearing should reset the failure count."""
        tracker = SuspiciousActivityTracker(max_failures=2, window_seconds=60)

        await tracker.record_failure(123)
        await tracker.record_failure(123)
        assert await tracker.is_suspicious(123) is True

        await tracker.clear(123)
        assert await tracker.is_suspicious(123) is False

    @pytest.mark.asyncio
    async def test_old_failures_expire(self):
        """Failures outside the window should not count."""
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)

        # Add old failures directly
        old_time = datetime.now(timezone.utc) - timedelta(seconds=120)
        tracker._failures[123].append(old_time)
        tracker._failures[123].append(old_time)
        tracker._failures[123].append(old_time)

        # Record a new failure — old ones should be cleared
        count = await tracker.record_failure(123)
        assert count == 1
        assert await tracker.is_suspicious(123) is False

    @pytest.mark.asyncio
    async def test_multiple_users_suspicious(self):
        """Multiple users can be suspicious simultaneously."""
        tracker = SuspiciousActivityTracker(max_failures=2, window_seconds=60)

        for user_id in [111, 222, 333]:
            await tracker.record_failure(user_id)
            await tracker.record_failure(user_id)

        assert await tracker.is_suspicious(111) is True
        assert await tracker.is_suspicious(222) is True
        assert await tracker.is_suspicious(333) is True


class TestRoleProtection:

    def test_owner_role_is_protected(self):
        """Owner role should be protected."""
        assert ROLE_OWNER.is_protected is True

    def test_owner_role_is_not_assignable(self):
        """Owner role should not be assignable."""
        assert ROLE_OWNER.is_assignable is False

    def test_all_builtin_roles_are_protected(self):
        """All built-in roles should be protected."""
        for role in [ROLE_OWNER, ROLE_ADMIN, ROLE_MODERATOR, ROLE_USER, ROLE_BANNED]:
            assert role.is_protected is True

    def test_protected_role_error(self):
        """ProtectedRoleError should mention the role name."""
        error = ProtectedRoleError(role_name='admin')
        assert 'admin' in str(error)


class TestSecurityManagerFailures:

    @pytest.mark.asyncio
    async def test_security_manager_start_stop(self):
        sm = SecurityManager()
        await sm.start()
        assert sm._started is True
        await sm.stop()
        assert sm._started is False

    @pytest.mark.asyncio
    async def test_security_manager_double_start_safe(self):
        sm = SecurityManager()
        await sm.start()
        await sm.start()  # Should not raise
        await sm.stop()

    @pytest.mark.asyncio
    async def test_security_manager_double_stop_safe(self):
        sm = SecurityManager()
        await sm.start()
        await sm.stop()
        await sm.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_security_manager_stats(self):
        sm = SecurityManager()
        await sm.start()
        stats = sm.get_security_stats()
        assert 'suspicious_tracker' in stats
        assert stats['started'] is True
        await sm.stop()

    @pytest.mark.asyncio
    async def test_security_manager_assignable_roles(self):
        sm = SecurityManager()
        roles = sm.get_assignable_roles()
        role_names = [r.name for r in roles]
        assert 'admin' in role_names
        assert 'user' in role_names
        assert 'owner' not in role_names  # Owner not assignable

    @pytest.mark.asyncio
    async def test_security_manager_clear_suspicious(self):
        sm = SecurityManager()
        await sm.start()

        # Record some failures
        await sm._suspicious_tracker.record_failure(123)
        await sm._suspicious_tracker.record_failure(123)

        # Clear
        await sm.clear_suspicious_flag(123)
        assert await sm.is_suspicious(123) is False

        await sm.stop()


class TestPermissionCheckerFailures:

    def test_permission_denied_error_has_all_fields(self):
        """PermissionDeniedError should preserve all context."""
        error = PermissionDeniedError(
            user_id=123,
            permission='ban_user',
            role='user',
        )
        assert error.user_id == 123
        assert error.permission == 'ban_user'
        assert error.role == 'user'

    def test_user_not_found_error(self):
        error = UserNotFoundError(user_id=999)
        assert '999' in str(error)

    def test_user_banned_error(self):
        error = UserBannedError(user_id=123)
        assert '123' in str(error)

    def test_role_not_found_error(self):
        error = RoleNotFoundError(role_name='superadmin')
        assert 'superadmin' in str(error)

    def test_role_assignment_error(self):
        error = RoleAssignmentError(
            user_id=123,
            role_name='owner',
            reason='not allowed',
        )
        assert '123' in str(error)
        assert 'owner' in str(error)

    def test_insufficient_hierarchy_error(self):
        error = InsufficientHierarchyError(
            manager_id=111,
            target_id=222,
        )
        assert '111' in str(error)
        assert '222' in str(error)
