"""
test_auth_service_failures.py

Tests for AuthService failure scenarios.

Tests:
- Authentication with banned users
- Authentication with non-existent users
- Role check failures
- Permission hierarchy violations
- Self-modification prevention
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.models.user import User, UserRole
from bot.services.auth_service import AuthService
from bot.services.user_service import UserService


class TestAuthServiceFailures:

    @pytest.mark.asyncio
    async def test_authenticate_banned_user_returns_none(self):
        """Banned users should not be authenticated."""
        # Create a mock user service
        mock_user_service = AsyncMock(spec=UserService)
        banned_user = User(
            telegram_id=123,
            role=UserRole.BANNED,
            is_active=False,
        )
        mock_user_service.get_or_create_user = AsyncMock(return_value=banned_user)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.authenticate_user(
            telegram_id=123,
            first_name='Banned',
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_inactive_user_returns_none(self):
        """Inactive users should not be authenticated."""
        mock_user_service = AsyncMock(spec=UserService)
        inactive_user = User(
            telegram_id=456,
            role=UserRole.USER,
            is_active=False,
        )
        mock_user_service.get_or_create_user = AsyncMock(return_value=inactive_user)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.authenticate_user(telegram_id=456)
        assert result is None

    @pytest.mark.asyncio
    async def test_authenticate_active_user_returns_user(self):
        """Active users should be authenticated."""
        mock_user_service = AsyncMock(spec=UserService)
        active_user = User(
            telegram_id=789,
            role=UserRole.USER,
            is_active=True,
        )
        mock_user_service.get_or_create_user = AsyncMock(return_value=active_user)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.authenticate_user(telegram_id=789)
        assert result is not None
        assert result.telegram_id == 789

    @pytest.mark.asyncio
    async def test_check_role_nonexistent_user_returns_false(self):
        """Role check for non-existent user should return False."""
        mock_user_service = AsyncMock(spec=UserService)
        mock_user_service.get_user = AsyncMock(return_value=None)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.check_role(999, UserRole.ADMIN)
        assert result is False

    @pytest.mark.asyncio
    async def test_check_role_owner_always_passes(self):
        """Owner role should pass any role check."""
        mock_user_service = AsyncMock(spec=UserService)
        owner = User(
            telegram_id=123,
            role=UserRole.OWNER,
            is_active=True,
        )
        mock_user_service.get_user = AsyncMock(return_value=owner)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        # Owner should pass even for admin-only checks
        result = await auth.check_role(123, UserRole.ADMIN)
        assert result is True

    @pytest.mark.asyncio
    async def test_require_admin_non_admin_raises(self):
        """require_admin should raise PermissionError for non-admins."""
        mock_user_service = AsyncMock(spec=UserService)
        regular_user = User(
            telegram_id=123,
            role=UserRole.USER,
            is_active=True,
        )
        mock_user_service.get_user = AsyncMock(return_value=regular_user)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        with pytest.raises(PermissionError):
            await auth.require_admin(123)

    @pytest.mark.asyncio
    async def test_require_admin_banned_user_raises(self):
        """require_admin should raise for banned users."""
        mock_user_service = AsyncMock(spec=UserService)
        banned_user = User(
            telegram_id=123,
            role=UserRole.BANNED,
            is_active=False,
        )
        mock_user_service.get_user = AsyncMock(return_value=banned_user)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        with pytest.raises(PermissionError):
            await auth.require_admin(123)

    @pytest.mark.asyncio
    async def test_require_admin_nonexistent_user_raises(self):
        """require_admin should raise for non-existent users."""
        mock_user_service = AsyncMock(spec=UserService)
        mock_user_service.get_user = AsyncMock(return_value=None)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        with pytest.raises(PermissionError):
            await auth.require_admin(999)

    @pytest.mark.asyncio
    async def test_require_admin_admin_passes(self):
        """require_admin should return user for admins."""
        mock_user_service = AsyncMock(spec=UserService)
        admin = User(
            telegram_id=123,
            role=UserRole.ADMIN,
            is_active=True,
        )
        mock_user_service.get_user = AsyncMock(return_value=admin)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.require_admin(123)
        assert result is admin

    @pytest.mark.asyncio
    async def test_require_admin_owner_passes(self):
        """require_admin should return user for owner."""
        mock_user_service = AsyncMock(spec=UserService)
        owner = User(
            telegram_id=123,
            role=UserRole.OWNER,
            is_active=True,
        )
        mock_user_service.get_user = AsyncMock(return_value=owner)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.require_admin(123)
        assert result is owner

    @pytest.mark.asyncio
    async def test_require_owner_non_owner_raises(self):
        """require_owner should raise for non-owners."""
        mock_user_service = AsyncMock(spec=UserService)
        admin = User(
            telegram_id=123,
            role=UserRole.ADMIN,
            is_active=True,
        )
        mock_user_service.get_user = AsyncMock(return_value=admin)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        with pytest.raises(PermissionError):
            await auth.require_owner(123)

    @pytest.mark.asyncio
    async def test_require_owner_owner_passes(self):
        """require_owner should return user for owner."""
        mock_user_service = AsyncMock(spec=UserService)
        owner = User(
            telegram_id=123,
            role=UserRole.OWNER,
            is_active=True,
        )
        mock_user_service.get_user = AsyncMock(return_value=owner)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.require_owner(123)
        assert result is owner

    @pytest.mark.asyncio
    async def test_is_admin_nonexistent_user(self):
        """is_admin should return False for non-existent users."""
        mock_user_service = AsyncMock(spec=UserService)
        mock_user_service.get_user = AsyncMock(return_value=None)

        auth = AuthService(session=MagicMock())
        auth.user_service = mock_user_service

        result = await auth.is_admin(999)
        assert result is False

    @pytest.mark.asyncio
    async def test_is_owner_checks_env_id(self):
        """is_owner should check against BOT_OWNER_ID."""
        with patch('bot.services.auth_service.settings') as mock_settings:
            mock_settings.BOT_OWNER_ID = 123456

            auth = AuthService(session=MagicMock())
            auth.user_service = AsyncMock(spec=UserService)

            result = await auth.is_owner(123456)
            assert result is True

            result = await auth.is_owner(999999)
            assert result is False
