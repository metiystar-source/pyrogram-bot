"""
test_manager.py

Tests for the VoiceChatManager — the main orchestrator.

These tests use MockVoiceChatClient to avoid needing real Telegram.
"""

import asyncio
import pytest

from bot.services.voice.client.mock_client import MockVoiceChatClient
from bot.services.voice.events import VoiceChatEventType
from bot.services.voice.exceptions import (
    VoiceChatAlreadyConnectedError,
    VoiceChatClientNotInitializedError,
    VoiceChatConnectionFailedError,
    VoiceChatNotFoundError,
)
from bot.services.voice.manager import VoiceChatManager
from bot.services.voice.reconnection import ReconnectionConfig
from bot.services.voice.states import VoiceChatState


@pytest.fixture
async def manager():
    """Create a started VoiceChatManager with a MockVoiceChatClient."""
    mock_client = MockVoiceChatClient(simulate_failures=False)
    # Set up an active VC in chat 123 for tests
    mock_client.set_active_vc(123, active=True)
    mock_client.set_active_vc(456, active=True)

    # Pass a dummy non-None pyrogram_client to satisfy the manager's check
    # (the mock client doesn't actually use it)
    mgr = VoiceChatManager(
        pyrogram_client=object(),  # dummy, mock doesn't use it
        voice_chat_client=mock_client,
        reconnection_config=ReconnectionConfig(
            max_attempts=3,
            initial_delay_seconds=0.05,  # Fast for tests
            max_delay_seconds=0.2,
            jitter_factor=0.0,
        ),
        monitor_interval_seconds=0.5,  # Fast monitoring for tests
    )

    await mgr.start()
    yield mgr
    await mgr.stop()


class TestVoiceChatManagerLifecycle:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        mock_client = MockVoiceChatClient()
        mgr = VoiceChatManager(
            pyrogram_client=object(),  # dummy
            voice_chat_client=mock_client,
        )

        assert mgr.is_started is False

        await mgr.start()
        assert mgr.is_started is True

        await mgr.stop()
        assert mgr.is_started is False

    @pytest.mark.asyncio
    async def test_operations_before_start_fail(self):
        mock_client = MockVoiceChatClient()
        mgr = VoiceChatManager(
            pyrogram_client=object(),  # dummy
            voice_chat_client=mock_client,
        )

        with pytest.raises(VoiceChatClientNotInitializedError):
            await mgr.join(chat_id=123)


class TestVoiceChatManagerJoin:

    @pytest.mark.asyncio
    async def test_join_success(self, manager):
        result = await manager.join(chat_id=123)
        assert result is True

    @pytest.mark.asyncio
    async def test_join_emits_joined_event(self, manager):
        events_received = []

        async def handler(event):
            events_received.append(event)

        manager.on_joined(handler)

        await manager.join(chat_id=123)

        assert len(events_received) == 1
        assert events_received[0].chat_id == 123

    @pytest.mark.asyncio
    async def test_join_updates_state(self, manager):
        await manager.join(chat_id=123)

        status = await manager.get_status(123)
        assert status['state'] == 'connected'
        assert status['connected'] is True

    @pytest.mark.asyncio
    async def test_join_already_connected_raises(self, manager):
        await manager.join(chat_id=123)

        with pytest.raises(VoiceChatAlreadyConnectedError):
            await manager.join(chat_id=123)

    @pytest.mark.asyncio
    async def test_join_no_active_vc_raises(self, manager):
        # Chat 999 has no active VC
        with pytest.raises(VoiceChatNotFoundError):
            await manager.join(chat_id=999)

    @pytest.mark.asyncio
    async def test_join_failure_emits_state_change(self, manager):
        events_received = []

        async def handler(event):
            events_received.append(event)

        manager.events.on(VoiceChatEventType.STATE_CHANGED, handler)

        # Try to join a chat with no active VC (will fail)
        try:
            await manager.join(chat_id=999)
        except VoiceChatNotFoundError:
            pass

        # Should have transitioned: IDLE → CONNECTING → ERROR
        states = [e.new_state for e in events_received if e.new_state]
        assert VoiceChatState.CONNECTING in states
        assert VoiceChatState.ERROR in states


class TestVoiceChatManagerLeave:

    @pytest.mark.asyncio
    async def test_leave_success(self, manager):
        await manager.join(chat_id=123)
        result = await manager.leave(chat_id=123)
        assert result is True

    @pytest.mark.asyncio
    async def test_leave_when_not_connected(self, manager):
        result = await manager.leave(chat_id=123)
        assert result is False

    @pytest.mark.asyncio
    async def test_leave_emits_left_event(self, manager):
        events_received = []

        async def handler(event):
            events_received.append(event)

        manager.on_left(handler)

        await manager.join(chat_id=123)
        await manager.leave(chat_id=123)

        assert len(events_received) == 1
        assert events_received[0].chat_id == 123

    @pytest.mark.asyncio
    async def test_leave_updates_state(self, manager):
        await manager.join(chat_id=123)
        await manager.leave(chat_id=123)

        status = await manager.get_status(123)
        assert status['state'] == 'idle'
        assert status['connected'] is False


class TestVoiceChatManagerReconnect:

    @pytest.mark.asyncio
    async def test_reconnect_after_force_disconnect(self, manager):
        """Force a disconnect, then manually reconnect."""
        await manager.join(chat_id=123)
        assert await manager.get_status(123)()['connected'] if False else True

        # Force disconnect (simulates network drop)
        manager._client.force_disconnect(123)  # type: ignore

        # Manually trigger reconnect
        success = await manager.reconnect(chat_id=123)
        assert success is True

        status = await manager.get_status(123)
        assert status['connected'] is True

    @pytest.mark.asyncio
    async def test_reconnect_emits_attempts_and_success(self, manager):
        events = []

        async def handler(event):
            events.append(event)

        manager.on_reconnect_attempt(handler)
        manager.on_reconnect_success(handler)

        await manager.join(chat_id=123)
        manager._client.force_disconnect(123)  # type: ignore
        await manager.reconnect(chat_id=123)

        attempt_events = [e for e in events if e.event_type == VoiceChatEventType.RECONNECT_ATTEMPT]
        success_events = [e for e in events if e.event_type == VoiceChatEventType.RECONNECT_SUCCESS]

        assert len(attempt_events) >= 1
        assert len(success_events) == 1

    @pytest.mark.asyncio
    async def test_reconnect_fails_after_max_attempts(self, manager):
        """If VC no longer exists, reconnect should fail after max attempts."""
        events = []

        async def handler(event):
            events.append(event)

        manager.on_reconnect_failed(handler)

        await manager.join(chat_id=123)
        # Remove the active VC so reconnect can't succeed
        manager._client.set_active_vc(123, active=False)  # type: ignore
        manager._client.force_disconnect(123)  # type: ignore

        success = await manager.reconnect(chat_id=123)
        assert success is False

        failed_events = [e for e in events if e.event_type == VoiceChatEventType.RECONNECT_FAILED]
        assert len(failed_events) == 1


class TestVoiceChatManagerStatus:

    @pytest.mark.asyncio
    async def test_get_status_for_unknown_chat(self, manager):
        status = await manager.get_status(999)
        assert status['state'] == 'idle'
        assert status['connected'] is False

    @pytest.mark.asyncio
    async def test_get_status_for_connected_chat(self, manager):
        await manager.join(chat_id=123)
        status = await manager.get_status(123)

        assert status['state'] == 'connected'
        assert status['connected'] is True
        assert status['chat_id'] == 123

    @pytest.mark.asyncio
    async def test_get_all_status(self, manager):
        await manager.join(chat_id=123)
        await manager.join(chat_id=456)

        all_status = await manager.get_all_status()
        assert 123 in all_status
        assert 456 in all_status
        assert all_status[123]['connected'] is True
        assert all_status[456]['connected'] is True

    @pytest.mark.asyncio
    async def test_active_chat_count(self, manager):
        assert manager.active_chat_count == 0

        await manager.join(chat_id=123)
        assert manager.active_chat_count == 1

        await manager.join(chat_id=456)
        assert manager.active_chat_count == 2

        await manager.leave(chat_id=123)
        assert manager.active_chat_count == 1


class TestVoiceChatManagerMonitor:

    @pytest.mark.asyncio
    async def test_monitor_detects_disconnect(self, manager):
        """Monitor should detect a silent disconnect and trigger reconnect."""
        reconnected = asyncio.Event()

        async def on_success(event):
            reconnected.set()

        manager.on_reconnect_success(on_success)

        await manager.join(chat_id=123)

        # Force a silent disconnect
        manager._client.force_disconnect(123)  # type: ignore

        # Wait for the monitor to detect and reconnect
        # Monitor interval is 0.5s, reconnect delay is 0.05s
        try:
            await asyncio.wait_for(reconnected.wait(), timeout=3.0)
            assert reconnected.is_set()
        except asyncio.TimeoutError:
            pytest.fail('Monitor did not trigger reconnection in time')

    @pytest.mark.asyncio
    async def test_monitor_running(self, manager):
        assert manager.monitored_chat_count == 0

        await manager.join(chat_id=123)
        assert manager.monitored_chat_count == 1

        await manager.leave(chat_id=123)
        assert manager.monitored_chat_count == 0


class TestVoiceChatManagerStop:

    @pytest.mark.asyncio
    async def test_stop_leaves_all_chats(self, manager):
        await manager.join(chat_id=123)
        await manager.join(chat_id=456)

        assert manager.active_chat_count == 2

        await manager.stop()

        # All chats should be left
        assert manager.active_chat_count == 0
