"""
test_middleware_failures.py

Tests for middleware failure scenarios.

Tests:
- Auth middleware with banned users
- Permission middleware blocking
- Rate limit middleware enforcement
- Logging middleware with errors
- Middleware exception handling
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from pyrogram.types import Message, CallbackQuery, Chat, User as PyrogramUser
from pyrogram.enums import ChatType

from bot.middleware.auth import AuthMiddleware
from bot.middleware.permission import PermissionMiddleware
from bot.middleware.rate_limit import RateLimitMiddleware
from bot.middleware.logging import LoggingMiddleware
from bot.middleware.base import BaseMiddleware
from bot.models.user import User, UserRole


def make_message(
    user_id: int = 123,
    chat_id: int = 456,
    text: str = 'test',
    chat_type: str = 'private',
) -> Message:
    """Create a mock Message object."""
    msg = MagicMock(spec=Message)
    msg.from_user = MagicMock(spec=PyrogramUser)
    msg.from_user.id = user_id
    msg.from_user.first_name = 'Test'
    msg.from_user.last_name = 'User'
    msg.from_user.username = 'testuser'
    msg.from_user.language_code = 'en'

    msg.chat = MagicMock(spec=Chat)
    msg.chat.id = chat_id
    msg.chat.type = MagicMock(spec=ChatType)
    msg.chat.type.value = chat_type

    msg.text = text
    msg.caption = None  # Add caption attribute (used by LoggingMiddleware)
    msg.command = [text.lstrip('/')] if text.startswith('/') else None
    msg.reply = AsyncMock()
    msg.answer = AsyncMock()

    return msg


def make_callback_query(
    user_id: int = 123,
    chat_id: int = 456,
    data: str = 'test',
) -> CallbackQuery:
    """Create a mock CallbackQuery object."""
    cq = MagicMock(spec=CallbackQuery)
    cq.from_user = MagicMock(spec=PyrogramUser)
    cq.from_user.id = user_id
    cq.from_user.first_name = 'Test'
    cq.from_user.username = 'testuser'
    cq.from_user.language_code = 'en'

    cq.message = MagicMock(spec=Message)
    cq.message.chat = MagicMock(spec=Chat)
    cq.message.chat.id = chat_id
    cq.message.caption = None

    cq.data = data
    cq.answer = AsyncMock()

    return cq


class TestAuthMiddlewareFailures:

    @pytest.mark.asyncio
    async def test_no_user_passes_through(self):
        """Messages without a user (channel posts) should pass through."""
        middleware = AuthMiddleware()
        msg = make_message()
        msg.from_user = None

        # Mock the next handler
        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is True

    @pytest.mark.asyncio
    async def test_banned_user_is_blocked(self):
        """Banned users should not reach the next handler."""
        middleware = AuthMiddleware()

        # Mock AuthService to return None (banned)
        with patch('bot.middleware.auth.async_session_factory') as mock_session_factory:
            mock_session = AsyncMock()
            mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=None)

            with patch('bot.middleware.auth.AuthService') as mock_auth_class:
                mock_auth = AsyncMock()
                mock_auth.authenticate_user = AsyncMock(return_value=None)  # Banned
                mock_auth_class.return_value = mock_auth

                msg = make_message(user_id=123)
                next_called = False

                async def next_handler(client, update):
                    nonlocal next_called
                    next_called = True

                await middleware.process(MagicMock(), msg, next_handler)

                # Banned user should be blocked
                assert next_called is False
                # And a reply should be sent
                msg.reply.assert_called_once()

    @pytest.mark.asyncio
    async def test_active_user_passes_through(self):
        """Active users should reach the next handler."""
        middleware = AuthMiddleware()

        with patch('bot.middleware.auth.async_session_factory') as mock_session_factory:
            mock_session = AsyncMock()
            mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=None)

            with patch('bot.middleware.auth.AuthService') as mock_auth_class:
                mock_auth = AsyncMock()
                active_user = User(
                    telegram_id=123,
                    role=UserRole.USER,
                    is_active=True,
                )
                mock_auth.authenticate_user = AsyncMock(return_value=active_user)
                mock_auth_class.return_value = mock_auth

                msg = make_message(user_id=123)
                next_called = False

                async def next_handler(client, update):
                    nonlocal next_called
                    next_called = True

                await middleware.process(MagicMock(), msg, next_handler)

                assert next_called is True


class TestPermissionMiddlewareFailures:

    @pytest.mark.asyncio
    async def test_no_user_passes_through(self):
        """Updates without authenticated user should pass through."""
        middleware = PermissionMiddleware()
        msg = make_message()
        msg._user = None

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is True

    @pytest.mark.asyncio
    async def test_active_user_passes_through(self):
        """Active (non-banned) users should pass through."""
        middleware = PermissionMiddleware()
        msg = make_message()
        msg._user = User(
            telegram_id=123,
            role=UserRole.USER,
            is_active=True,
        )

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is True

    @pytest.mark.asyncio
    async def test_banned_user_blocked(self):
        """Banned users should be blocked."""
        middleware = PermissionMiddleware()
        msg = make_message()
        msg._user = User(
            telegram_id=123,
            role=UserRole.BANNED,
            is_active=False,
        )

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is False
        msg.reply.assert_called_once()


class TestRateLimitMiddlewareFailures:

    @pytest.mark.asyncio
    async def test_rate_limit_exceeded_blocks_user(self):
        """When rate limit is exceeded, user should be blocked."""
        from bot.core.config import settings

        middleware = RateLimitMiddleware()
        middleware.enabled = True
        middleware.max = 2
        middleware.window = 60

        msg = make_message(user_id=123)

        # Mock the owner ID to not match
        with patch.object(settings, 'BOT_OWNER_ID', 999999):
            next_count = 0

            async def next_handler(client, update):
                nonlocal next_count
                next_count += 1

            # First 2 requests should pass
            await middleware.process(MagicMock(), msg, next_handler)
            await middleware.process(MagicMock(), msg, next_handler)
            assert next_count == 2

            # 3rd request should be blocked
            await middleware.process(MagicMock(), msg, next_handler)
            assert next_count == 2  # Still 2, not 3
            msg.reply.assert_called()

    @pytest.mark.asyncio
    async def test_owner_exempt_from_rate_limit(self):
        """Owner should not be rate limited."""
        from bot.core.config import settings

        middleware = RateLimitMiddleware()
        middleware.enabled = True
        middleware.max = 1
        middleware.window = 60

        msg = make_message(user_id=123)

        with patch.object(settings, 'BOT_OWNER_ID', 123):
            next_count = 0

            async def next_handler(client, update):
                nonlocal next_count
                next_count += 1

            # Multiple requests from owner should all pass
            for _ in range(5):
                await middleware.process(MagicMock(), msg, next_handler)

            assert next_count == 5

    @pytest.mark.asyncio
    async def test_disabled_rate_limit_passes_all(self):
        """When rate limiting is disabled, all requests should pass."""
        middleware = RateLimitMiddleware()
        middleware.enabled = False

        msg = make_message(user_id=123)

        next_count = 0

        async def next_handler(client, update):
            nonlocal next_count
            next_count += 1

        for _ in range(10):
            await middleware.process(MagicMock(), msg, next_handler)

        assert next_count == 10

    @pytest.mark.asyncio
    async def test_no_user_passes_through(self):
        """Messages without a user should pass through."""
        middleware = RateLimitMiddleware()
        msg = make_message()
        msg.from_user = None

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is True


class TestLoggingMiddleware:

    @pytest.mark.asyncio
    async def test_logging_message_passes_through(self):
        """Logging middleware should always pass the update through."""
        middleware = LoggingMiddleware()
        msg = make_message(text='/start')

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is True

    @pytest.mark.asyncio
    async def test_logging_callback_query_passes_through(self):
        """Logging middleware should handle callback queries."""
        middleware = LoggingMiddleware()
        cq = make_callback_query(data='menu:profile')
        # Add caption=None to avoid AttributeError
        cq.message.caption = None

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), cq, next_handler)
        assert next_called is True

    @pytest.mark.asyncio
    async def test_logging_no_user(self):
        """Should handle updates without a user."""
        middleware = LoggingMiddleware()
        msg = make_message()
        msg.from_user = None

        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await middleware.process(MagicMock(), msg, next_handler)
        assert next_called is True


class TestBaseMiddleware:

    def test_cannot_instantiate_abstract(self):
        """BaseMiddleware is abstract and should not be instantiable."""
        with pytest.raises(TypeError):
            BaseMiddleware()

    @pytest.mark.asyncio
    async def test_custom_middleware_continues_propagation(self):
        """A simple middleware that calls next should continue propagation."""
        class SimpleMiddleware(BaseMiddleware):
            async def process(self, client, update, next):
                await next(client, update)

        mw = SimpleMiddleware()
        handler = mw.create_handler()

        msg = make_message()
        next_called = False

        # The handler wraps the middleware
        # We can't easily test the full Pyrogram handler flow,
        # but we can verify the middleware logic works
        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await mw.process(MagicMock(), msg, next_handler)
        assert next_called is True

    @pytest.mark.asyncio
    async def test_middleware_stops_propagation(self):
        """A middleware that doesn't call next should stop propagation."""
        class BlockingMiddleware(BaseMiddleware):
            async def process(self, client, update, next):
                pass  # Don't call next

        mw = BlockingMiddleware()
        msg = make_message()
        next_called = False

        async def next_handler(client, update):
            nonlocal next_called
            next_called = True

        await mw.process(MagicMock(), msg, next_handler)
        assert next_called is False
