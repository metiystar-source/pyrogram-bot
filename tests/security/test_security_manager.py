"""
test_security_manager.py

Tests for SecurityManager and SuspiciousActivityTracker.

Uses MockPlayer internally and doesn't require a real database
(for the tracker tests). Permission checker tests use in-memory
mocks.
"""

import asyncio
import pytest
from datetime import timezone, datetime, timedelta

from bot.services.security.security_manager import (
    SecurityManager,
    SuspiciousActivityTracker,
)
from bot.services.security.permissions import Permission
from bot.services.security.exceptions import (
    PermissionDeniedError,
    UserBannedError,
    UserNotFoundError,
    SelfModificationError,
    InsufficientHierarchyError,
    RoleAssignmentError,
)


class TestSuspiciousActivityTracker:

    @pytest.mark.asyncio
    async def test_record_failure(self):
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)
        count = await tracker.record_failure(123)
        assert count == 1

    @pytest.mark.asyncio
    async def test_multiple_failures(self):
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)
        await tracker.record_failure(123)
        await tracker.record_failure(123)
        count = await tracker.record_failure(123)
        assert count == 3

    @pytest.mark.asyncio
    async def test_is_suspicious_below_threshold(self):
        tracker = SuspiciousActivityTracker(max_failures=5, window_seconds=60)
        await tracker.record_failure(123)
        await tracker.record_failure(123)
        assert await tracker.is_suspicious(123) is False

    @pytest.mark.asyncio
    async def test_is_suspicious_at_threshold(self):
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)
        await tracker.record_failure(123)
        await tracker.record_failure(123)
        await tracker.record_failure(123)
        assert await tracker.is_suspicious(123) is True

    @pytest.mark.asyncio
    async def test_clear(self):
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)
        await tracker.record_failure(123)
        await tracker.record_failure(123)
        await tracker.record_failure(123)
        assert await tracker.is_suspicious(123) is True

        await tracker.clear(123)
        assert await tracker.is_suspicious(123) is False

    @pytest.mark.asyncio
    async def test_old_failures_expired(self):
        tracker = SuspiciousActivityTracker(max_failures=3, window_seconds=60)
        # Add old failures directly to the deque
        old_time = datetime.now(timezone.utc) - timedelta(seconds=120)
        tracker._failures[123].append(old_time)
        tracker._failures[123].append(old_time)
        tracker._failures[123].append(old_time)

        # Record a new failure — should clear old ones
        count = await tracker.record_failure(123)
        assert count == 1  # Only the new one
        assert await tracker.is_suspicious(123) is False

    def test_get_stats(self):
        tracker = SuspiciousActivityTracker(max_failures=5, window_seconds=120)
        stats = tracker.get_stats()
        assert stats['max_failures'] == 5
        assert stats['window_seconds'] == 120
        assert stats['tracked_users'] == 0


class TestSecurityManagerLifecycle:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        sm = SecurityManager()
        assert sm._started is False

        await sm.start()
        assert sm._started is True

        await sm.stop()
        assert sm._started is False

    @pytest.mark.asyncio
    async def test_double_start_is_safe(self):
        sm = SecurityManager()
        await sm.start()
        await sm.start()  # Should not raise
        await sm.stop()

    @pytest.mark.asyncio
    async def test_double_stop_is_safe(self):
        sm = SecurityManager()
        await sm.start()
        await sm.stop()
        await sm.stop()  # Should not raise


class TestSecurityManagerAssignableRoles:

    def test_get_assignable_roles(self):
        sm = SecurityManager()
        roles = sm.get_assignable_roles()
        assert len(roles) > 0
        # Owner should not be in assignable roles
        role_names = [r.name for r in roles]
        assert 'owner' not in role_names
        assert 'admin' in role_names
        assert 'user' in role_names


class TestSecurityManagerStats:

    @pytest.mark.asyncio
    async def test_get_security_stats(self):
        sm = SecurityManager()
        await sm.start()
        stats = sm.get_security_stats()
        assert 'suspicious_tracker' in stats
        assert stats['started'] is True
        await sm.stop()
