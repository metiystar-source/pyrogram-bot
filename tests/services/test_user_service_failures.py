"""
test_user_service_failures.py

Tests for UserService failure scenarios.

Tests:
- Ban/unban operations
- Promote/demote with edge cases
- Owner protection
- Non-existent user handling
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.models.user import User, UserRole
from bot.services.user_service import UserService


def make_mock_session():
    """Create a proper async mock session."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    return session


class TestUserServiceFailures:

    @pytest.mark.asyncio
    async def test_ban_owner_raises_value_error(self):
        """Banning the owner should raise ValueError."""
        mock_repo = AsyncMock()
        owner = User(
            telegram_id=123,
            role=UserRole.OWNER,
            is_active=True,
        )
        mock_repo.get_by_telegram_id = AsyncMock(return_value=owner)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        with pytest.raises(ValueError):
            await service.ban_user(123)

    @pytest.mark.asyncio
    async def test_ban_nonexistent_user(self):
        """Banning a non-existent user should still work (repo handles it)."""
        mock_repo = AsyncMock()
        mock_repo.get_by_telegram_id = AsyncMock(return_value=None)
        mock_repo.ban = AsyncMock(return_value=None)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        result = await service.ban_user(999)
        assert result is None

    @pytest.mark.asyncio
    async def test_promote_to_admin(self):
        """Promoting a user to admin should update role."""
        mock_repo = AsyncMock()
        promoted = User(
            telegram_id=123,
            role=UserRole.ADMIN,
            is_active=True,
        )
        mock_repo.update_role = AsyncMock(return_value=promoted)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        result = await service.promote_to_admin(123)
        assert result.role == UserRole.ADMIN

    @pytest.mark.asyncio
    async def test_demote_to_user(self):
        """Demoting an admin to user should update role."""
        mock_repo = AsyncMock()
        demoted = User(
            telegram_id=123,
            role=UserRole.USER,
            is_active=True,
        )
        mock_repo.update_role = AsyncMock(return_value=demoted)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        result = await service.demote_to_user(123)
        assert result.role == UserRole.USER

    @pytest.mark.asyncio
    async def test_get_user_nonexistent(self):
        """Getting a non-existent user should return None."""
        mock_repo = AsyncMock()
        mock_repo.get_by_telegram_id = AsyncMock(return_value=None)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        result = await service.get_user(999)
        assert result is None

    @pytest.mark.asyncio
    async def test_unban_user(self):
        """Unbanning should set role back to USER."""
        mock_repo = AsyncMock()
        unbanned = User(
            telegram_id=123,
            role=UserRole.USER,
            is_active=True,
        )
        mock_repo.unban = AsyncMock(return_value=unbanned)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        result = await service.unban_user(123)
        assert result.role == UserRole.USER

    @pytest.mark.asyncio
    async def test_get_stats(self):
        """Stats should return a dictionary with counts."""
        mock_repo = AsyncMock()
        mock_repo.get_stats = AsyncMock(return_value={
            'total': 100,
            'admins': 3,
            'banned': 5,
            'active': 92,
        })

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        stats = await service.get_stats()
        assert stats['total'] == 100
        assert stats['admins'] == 3
        assert stats['banned'] == 5
        assert stats['active'] == 92

    @pytest.mark.asyncio
    async def test_auto_assign_owner_role(self):
        """When BOT_OWNER_ID matches, owner role should be auto-assigned."""
        with patch('bot.services.user_service.settings') as mock_settings:
            mock_settings.BOT_OWNER_ID = 123

            mock_repo = AsyncMock()
            regular_user = User(
                telegram_id=123,
                role=UserRole.USER,
                is_active=True,
            )
            owner_user = User(
                telegram_id=123,
                role=UserRole.OWNER,
                is_active=True,
            )
            mock_repo.create_or_update_from_telegram = AsyncMock(return_value=regular_user)
            mock_repo.update_role = AsyncMock(return_value=owner_user)

            service = UserService(session=make_mock_session())
            service.user_repo = mock_repo

            result = await service.get_or_create_user(
                telegram_id=123,
                first_name='Owner',
            )
            assert result.role == UserRole.OWNER

    @pytest.mark.asyncio
    async def test_get_or_create_new_user(self):
        """Creating a new user should work."""
        mock_repo = AsyncMock()
        new_user = User(
            telegram_id=123,
            role=UserRole.USER,
            is_active=True,
        )
        mock_repo.create_or_update_from_telegram = AsyncMock(return_value=new_user)

        service = UserService(session=make_mock_session())
        service.user_repo = mock_repo

        with patch('bot.services.user_service.settings') as mock_settings:
            mock_settings.BOT_OWNER_ID = 999  # Not the owner
            result = await service.get_or_create_user(
                telegram_id=123,
                first_name='New User',
            )
            assert result is not None
            assert result.telegram_id == 123
