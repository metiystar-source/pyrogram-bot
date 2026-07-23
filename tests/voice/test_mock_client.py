"""
test_mock_client.py

Tests for the MockVoiceChatClient.
"""

import pytest

from bot.services.voice.client.mock_client import MockVoiceChatClient
from bot.services.voice.exceptions import (
    VoiceChatConnectionFailedError,
    VoiceChatNotFoundError,
)


class TestMockVoiceChatClient:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        client = MockVoiceChatClient()
        assert client.is_started() is False

        await client.start(pyrogram_client=None)
        assert client.is_started() is True

        await client.stop()
        assert client.is_started() is False

    @pytest.mark.asyncio
    async def test_join_requires_active_vc(self):
        """Should raise VoiceChatNotFoundError if no active VC in the chat."""
        client = MockVoiceChatClient()
        await client.start(None)

        with pytest.raises(VoiceChatNotFoundError):
            await client.join(chat_id=123)

    @pytest.mark.asyncio
    async def test_join_with_active_vc(self):
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)

        result = await client.join(chat_id=123)
        assert result is True

    @pytest.mark.asyncio
    async def test_join_when_already_connected(self):
        """Should return True (idempotent)."""
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)

        await client.join(chat_id=123)
        result = await client.join(chat_id=123)  # Second join
        assert result is True

    @pytest.mark.asyncio
    async def test_leave_when_connected(self):
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)
        await client.join(chat_id=123)

        result = await client.leave(chat_id=123)
        assert result is True

    @pytest.mark.asyncio
    async def test_leave_when_not_connected(self):
        """Should return False."""
        client = MockVoiceChatClient()
        await client.start(None)

        result = await client.leave(chat_id=123)
        assert result is False

    @pytest.mark.asyncio
    async def test_is_connected(self):
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)

        assert await client.is_connected(123) is False

        await client.join(chat_id=123)
        assert await client.is_connected(123) is True

        await client.leave(chat_id=123)
        assert await client.is_connected(123) is False

    @pytest.mark.asyncio
    async def test_get_active_chats(self):
        client = MockVoiceChatClient()
        await client.start(None)

        client.set_active_vc(100, active=True)
        client.set_active_vc(200, active=True)

        await client.join(chat_id=100)
        await client.join(chat_id=200)

        active = await client.get_active_chats()
        assert 100 in active
        assert 200 in active
        assert len(active) == 2

    @pytest.mark.asyncio
    async def test_simulated_failure(self):
        """Should fail join when simulate_failures is True."""
        client = MockVoiceChatClient(simulate_failures=True, failure_rate=1.0)
        await client.start(None)
        client.set_active_vc(123, active=True)

        with pytest.raises(VoiceChatConnectionFailedError):
            await client.join(chat_id=123)

    @pytest.mark.asyncio
    async def test_force_disconnect(self):
        """Force disconnect should remove from connected chats."""
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)
        await client.join(chat_id=123)

        assert await client.is_connected(123) is True

        client.force_disconnect(123)
        assert await client.is_connected(123) is False

    @pytest.mark.asyncio
    async def test_join_before_start_fails(self):
        """Should fail if client hasn't been started."""
        client = MockVoiceChatClient()

        with pytest.raises(VoiceChatConnectionFailedError):
            await client.join(chat_id=123)

    @pytest.mark.asyncio
    async def test_stop_leaves_all_chats(self):
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(100, active=True)
        client.set_active_vc(200, active=True)
        await client.join(chat_id=100)
        await client.join(chat_id=200)

        await client.stop()

        # After stop, no chats should be active
        assert await client.get_active_chats() == {}

    def test_get_connected_chat_count(self):
        client = MockVoiceChatClient()
        assert client.get_connected_chat_count() == 0
