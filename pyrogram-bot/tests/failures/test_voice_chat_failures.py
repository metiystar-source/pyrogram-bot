"""
test_voice_chat_failures.py

Tests for voice chat system failure scenarios.

Tests:
- Connection failures
- Reconnection exhaustion
- Monitor detection failures
- State machine violations
- Concurrent operations
- Force disconnect recovery
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.services.voice.exceptions import (
    VoiceChatError,
    VoiceChatNotConnectedError,
    VoiceChatAlreadyConnectedError,
    VoiceChatNotFoundError,
    VoiceChatConnectionFailedError,
    VoiceChatReconnectionFailedError,
    VoiceChatClientNotInitializedError,
)
from bot.services.voice.states import (
    VoiceChatState,
    can_transition,
    is_active_state,
    is_terminal_state,
)
from bot.services.voice.events import (
    VoiceChatEvent,
    VoiceChatEventEmitter,
    VoiceChatEventType,
)
from bot.services.voice.reconnection import (
    ReconnectionConfig,
    ReconnectionStrategy,
)
from bot.services.voice.monitor import VoiceChatMonitor
from bot.services.voice.client.mock_client import MockVoiceChatClient


class TestVoiceChatExceptions:

    def test_not_connected_error(self):
        error = VoiceChatNotConnectedError(chat_id=123)
        assert '123' in str(error)

    def test_already_connected_error(self):
        error = VoiceChatAlreadyConnectedError(chat_id=456)
        assert '456' in str(error)

    def test_not_found_error(self):
        error = VoiceChatNotFoundError(chat_id=789)
        assert '789' in str(error)

    def test_connection_failed_error(self):
        error = VoiceChatConnectionFailedError(chat_id=123, reason='timeout')
        assert '123' in str(error)
        assert 'timeout' in str(error)

    def test_reconnection_failed_error(self):
        error = VoiceChatReconnectionFailedError(chat_id=123, attempts=5)
        assert '123' in str(error)
        assert '5' in str(error)

    def test_client_not_initialized_error(self):
        error = VoiceChatClientNotInitializedError()
        assert len(str(error)) > 0


class TestStateMachineViolations:

    def test_idle_to_connected_forbidden(self):
        """Can't jump from IDLE directly to CONNECTED."""
        assert can_transition(VoiceChatState.IDLE, VoiceChatState.CONNECTED) is False

    def test_connected_to_idle_forbidden(self):
        """Must go through DISCONNECTING."""
        assert can_transition(VoiceChatState.CONNECTED, VoiceChatState.IDLE) is False

    def test_idle_to_connecting_allowed(self):
        assert can_transition(VoiceChatState.IDLE, VoiceChatState.CONNECTING) is True

    def test_connected_to_reconnecting_allowed(self):
        assert can_transition(VoiceChatState.CONNECTED, VoiceChatState.RECONNECTING) is True

    def test_reconnecting_to_connected_allowed(self):
        assert can_transition(VoiceChatState.RECONNECTING, VoiceChatState.CONNECTED) is True

    def test_reconnecting_to_error_allowed(self):
        assert can_transition(VoiceChatState.RECONNECTING, VoiceChatState.ERROR) is True

    def test_error_to_idle_allowed(self):
        """Recovery from error."""
        assert can_transition(VoiceChatState.ERROR, VoiceChatState.IDLE) is True


class TestEventEmitterFailures:

    @pytest.mark.asyncio
    async def test_handler_exception_does_not_block_others(self):
        """A failing handler should not prevent others from running."""
        emitter = VoiceChatEventEmitter()
        calls = []

        async def failing_handler(event):
            calls.append('failing')
            raise ValueError('Handler error')

        async def good_handler(event):
            calls.append('good')

        emitter.on(VoiceChatEventType.JOINED, failing_handler)
        emitter.on(VoiceChatEventType.JOINED, good_handler)

        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=123,
        ))

        assert 'failing' in calls
        assert 'good' in calls

    @pytest.mark.asyncio
    async def test_emit_with_no_handlers(self):
        """Emitting with no handlers should not raise."""
        emitter = VoiceChatEventEmitter()
        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=123,
        ))

    @pytest.mark.asyncio
    async def test_unsubscribe_nonexistent_handler(self):
        """Unsubscribing a handler that was never registered should be safe."""
        emitter = VoiceChatEventEmitter()

        async def handler(event):
            pass

        # Should not raise
        emitter.off(VoiceChatEventType.JOINED, handler)

    @pytest.mark.asyncio
    async def test_multiple_handlers_all_called(self):
        """All registered handlers should be called."""
        emitter = VoiceChatEventEmitter()
        call_count = 0

        async def handler1(event):
            nonlocal call_count
            call_count += 1

        async def handler2(event):
            nonlocal call_count
            call_count += 1

        async def handler3(event):
            nonlocal call_count
            call_count += 1

        emitter.on(VoiceChatEventType.JOINED, handler1)
        emitter.on(VoiceChatEventType.JOINED, handler2)
        emitter.on(VoiceChatEventType.JOINED, handler3)

        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=123,
        ))

        assert call_count == 3


class TestReconnectionFailures:

    def test_reconnection_config_defaults(self):
        config = ReconnectionConfig()
        assert config.max_attempts == 5
        assert config.initial_delay_seconds == 1.0
        assert config.max_delay_seconds == 60.0
        assert config.multiplier == 2.0
        assert config.jitter_factor == 0.25

    def test_reconnection_strategy_exhausts(self):
        """Strategy should stop after max_attempts."""
        config = ReconnectionConfig(max_attempts=3)
        strategy = ReconnectionStrategy(config)

        attempts = list(strategy)
        assert len(attempts) == 3

    def test_reconnection_strategy_reset(self):
        """Reset should allow reusing the strategy."""
        config = ReconnectionConfig(max_attempts=3)
        strategy = ReconnectionStrategy(config)

        list(strategy)
        assert strategy.has_attempts_left is False

        strategy.reset()
        assert strategy.has_attempts_left is True

    def test_reconnection_delays_increase(self):
        """Without jitter, delays should increase exponentially."""
        config = ReconnectionConfig(
            max_attempts=4,
            initial_delay_seconds=1.0,
            multiplier=2.0,
            jitter_factor=0.0,
        )
        strategy = ReconnectionStrategy(config)

        delays = [d for _, d in strategy]
        assert delays[0] == 1.0
        assert delays[1] == 2.0
        assert delays[2] == 4.0
        assert delays[3] == 8.0

    def test_reconnection_delay_capped(self):
        """Delays should not exceed max_delay."""
        config = ReconnectionConfig(
            max_attempts=10,
            initial_delay_seconds=1.0,
            max_delay_seconds=10.0,
            multiplier=2.0,
            jitter_factor=0.0,
        )
        strategy = ReconnectionStrategy(config)

        delays = [d for _, d in strategy]
        for delay in delays[4:]:  # After attempt 5
            assert delay <= 10.0


class TestMonitorFailures:

    @pytest.mark.asyncio
    async def test_monitor_start_stop(self):
        monitor = VoiceChatMonitor(
            check_interval_seconds=0.1,
            reconnect_callback=AsyncMock(),
            check_callback=AsyncMock(),
        )
        assert monitor.is_running is False

        await monitor.start()
        assert monitor.is_running is True

        await monitor.stop()
        assert monitor.is_running is False

    @pytest.mark.asyncio
    async def test_monitor_double_start_safe(self):
        monitor = VoiceChatMonitor(
            check_interval_seconds=1,
            reconnect_callback=AsyncMock(),
            check_callback=AsyncMock(),
        )
        await monitor.start()
        await monitor.start()  # Should not raise
        await monitor.stop()

    @pytest.mark.asyncio
    async def test_monitor_double_stop_safe(self):
        monitor = VoiceChatMonitor(
            check_interval_seconds=1,
            reconnect_callback=AsyncMock(),
            check_callback=AsyncMock(),
        )
        await monitor.start()
        await monitor.stop()
        await monitor.stop()  # Should not raise

    @pytest.mark.asyncio
    async def test_monitor_add_remove_chat(self):
        monitor = VoiceChatMonitor(
            check_interval_seconds=1,
            reconnect_callback=AsyncMock(),
            check_callback=AsyncMock(),
        )

        monitor.add_chat(123)
        assert 123 in monitor.monitored_chats
        assert monitor.monitored_chat_count == 1

        monitor.remove_chat(123)
        assert 123 not in monitor.monitored_chats
        assert monitor.monitored_chat_count == 0

    @pytest.mark.asyncio
    async def test_monitor_remove_nonexistent_chat_safe(self):
        monitor = VoiceChatMonitor(
            check_interval_seconds=1,
            reconnect_callback=AsyncMock(),
            check_callback=AsyncMock(),
        )
        # Should not raise
        monitor.remove_chat(999)

    @pytest.mark.asyncio
    async def test_monitor_triggers_reconnect_on_disconnect(self):
        """When check_callback returns False, reconnect should be called."""
        reconnect_called = asyncio.Event()

        async def check_callback(chat_id):
            return False  # Disconnected

        async def reconnect_callback(chat_id):
            reconnect_called.set()
            return True

        monitor = VoiceChatMonitor(
            check_interval_seconds=0.1,
            reconnect_callback=reconnect_callback,
            check_callback=check_callback,
        )

        monitor.add_chat(123)
        await monitor.start()

        try:
            await asyncio.wait_for(reconnect_called.wait(), timeout=2.0)
            assert reconnect_called.is_set()
        except asyncio.TimeoutError:
            pytest.fail('Reconnect was not triggered')
        finally:
            await monitor.stop()

    @pytest.mark.asyncio
    async def test_monitor_no_reconnect_when_healthy(self):
        """When check_callback returns True, reconnect should NOT be called."""
        reconnect_called = False

        async def check_callback(chat_id):
            return True  # Healthy

        async def reconnect_callback(chat_id):
            nonlocal reconnect_called
            reconnect_called = True
            return True

        monitor = VoiceChatMonitor(
            check_interval_seconds=0.1,
            reconnect_callback=reconnect_callback,
            check_callback=check_callback,
        )

        monitor.add_chat(123)
        await monitor.start()

        await asyncio.sleep(0.5)  # Let it check a few times
        await monitor.stop()

        assert reconnect_called is False

    @pytest.mark.asyncio
    async def test_monitor_check_callback_exception(self):
        """If check_callback raises, monitor should not crash."""
        async def failing_check(chat_id):
            raise Exception('Check failed')

        async def reconnect_callback(chat_id):
            return True

        monitor = VoiceChatMonitor(
            check_interval_seconds=0.1,
            reconnect_callback=reconnect_callback,
            check_callback=failing_check,
        )

        monitor.add_chat(123)
        await monitor.start()

        # Wait a bit to let the monitor run
        await asyncio.sleep(0.3)

        # Monitor should still be running
        assert monitor.is_running is True

        await monitor.stop()


class TestMockClientFailures:

    @pytest.mark.asyncio
    async def test_join_nonexistent_vc_raises(self):
        client = MockVoiceChatClient()
        await client.start(None)

        with pytest.raises(VoiceChatNotFoundError):
            await client.join(chat_id=999)  # No active VC

    @pytest.mark.asyncio
    async def test_join_before_start_raises(self):
        client = MockVoiceChatClient()

        with pytest.raises(VoiceChatConnectionFailedError):
            await client.join(chat_id=123)

    @pytest.mark.asyncio
    async def test_simulated_failure(self):
        client = MockVoiceChatClient(simulate_failures=True, failure_rate=1.0)
        await client.start(None)
        client.set_active_vc(123, active=True)

        with pytest.raises(VoiceChatConnectionFailedError):
            await client.join(chat_id=123)

    @pytest.mark.asyncio
    async def test_force_disconnect(self):
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)

        await client.join(chat_id=123)
        assert await client.is_connected(123) is True

        client.force_disconnect(123)
        assert await client.is_connected(123) is False

    @pytest.mark.asyncio
    async def test_leave_when_not_connected(self):
        client = MockVoiceChatClient()
        await client.start(None)

        result = await client.leave(chat_id=123)
        assert result is False

    @pytest.mark.asyncio
    async def test_stop_leaves_all_chats(self):
        client = MockVoiceChatClient()
        await client.start(None)

        client.set_active_vc(100, active=True)
        client.set_active_vc(200, active=True)

        await client.join(chat_id=100)
        await client.join(chat_id=200)

        await client.stop()

        assert await client.get_active_chats() == {}

    @pytest.mark.asyncio
    async def test_double_join_returns_true(self):
        """Joining when already connected should return True (idempotent)."""
        client = MockVoiceChatClient()
        await client.start(None)
        client.set_active_vc(123, active=True)

        result1 = await client.join(chat_id=123)
        result2 = await client.join(chat_id=123)

        assert result1 is True
        assert result2 is True
