"""
test_events.py

Tests for the voice chat event system.
"""

import asyncio
import pytest
from datetime import datetime

from bot.services.voice.events import (
    VoiceChatEvent,
    VoiceChatEventEmitter,
    VoiceChatEventType,
)
from bot.services.voice.states import VoiceChatState


class TestVoiceChatEvent:

    def test_event_creation(self):
        event = VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=123,
        )
        assert event.event_type == VoiceChatEventType.JOINED
        assert event.chat_id == 123
        assert isinstance(event.timestamp, datetime)

    def test_event_with_all_fields(self):
        event = VoiceChatEvent(
            event_type=VoiceChatEventType.STATE_CHANGED,
            chat_id=456,
            previous_state=VoiceChatState.IDLE,
            new_state=VoiceChatState.CONNECTED,
            reason='user requested',
            metadata={'source': 'manual'},
        )
        assert event.previous_state == VoiceChatState.IDLE
        assert event.new_state == VoiceChatState.CONNECTED
        assert event.reason == 'user requested'
        assert event.metadata == {'source': 'manual'}

    def test_event_to_dict(self):
        event = VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=789,
            new_state=VoiceChatState.CONNECTED,
        )
        d = event.to_dict()

        assert d['event_type'] == 'joined'
        assert d['chat_id'] == 789
        assert d['new_state'] == 'connected'
        assert 'timestamp' in d


class TestVoiceChatEventEmitter:

    @pytest.mark.asyncio
    async def test_subscribe_and_emit(self):
        emitter = VoiceChatEventEmitter()
        received = []

        async def handler(event):
            received.append(event)

        emitter.on(VoiceChatEventType.JOINED, handler)

        event = VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=123,
        )
        await emitter.emit(event)

        assert len(received) == 1
        assert received[0] is event

    @pytest.mark.asyncio
    async def test_global_handler_receives_all_events(self):
        emitter = VoiceChatEventEmitter()
        received = []

        async def handler(event):
            received.append(event)

        emitter.on(None, handler)  # None = subscribe to all

        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=1,
        ))
        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.LEFT,
            chat_id=2,
        ))

        assert len(received) == 2

    @pytest.mark.asyncio
    async def test_specific_handler_does_not_receive_other_events(self):
        emitter = VoiceChatEventEmitter()
        received = []

        async def handler(event):
            received.append(event)

        emitter.on(VoiceChatEventType.JOINED, handler)

        # Emit a LEFT event — handler should not be called
        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.LEFT,
            chat_id=1,
        ))

        assert len(received) == 0

    @pytest.mark.asyncio
    async def test_multiple_handlers_all_called(self):
        emitter = VoiceChatEventEmitter()
        calls = []

        async def handler1(event):
            calls.append('handler1')

        async def handler2(event):
            calls.append('handler2')

        emitter.on(VoiceChatEventType.JOINED, handler1)
        emitter.on(VoiceChatEventType.JOINED, handler2)

        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=1,
        ))

        assert len(calls) == 2
        assert 'handler1' in calls
        assert 'handler2' in calls

    @pytest.mark.asyncio
    async def test_handler_exception_does_not_block_others(self):
        emitter = VoiceChatEventEmitter()
        calls = []

        async def failing_handler(event):
            calls.append('failing')
            raise ValueError('Handler error')

        async def good_handler(event):
            calls.append('good')

        # Register failing first, then good
        emitter.on(VoiceChatEventType.JOINED, failing_handler)
        emitter.on(VoiceChatEventType.JOINED, good_handler)

        # Should not raise
        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=1,
        ))

        # Both handlers should have been called
        assert 'failing' in calls
        assert 'good' in calls

    @pytest.mark.asyncio
    async def test_unsubscribe(self):
        emitter = VoiceChatEventEmitter()
        received = []

        async def handler(event):
            received.append(event)

        emitter.on(VoiceChatEventType.JOINED, handler)
        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=1,
        ))
        assert len(received) == 1

        emitter.off(VoiceChatEventType.JOINED, handler)
        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=2,
        ))
        assert len(received) == 1  # Still 1, handler was removed

    @pytest.mark.asyncio
    async def test_clear(self):
        emitter = VoiceChatEventEmitter()
        received = []

        async def handler(event):
            received.append(event)

        emitter.on(VoiceChatEventType.JOINED, handler)
        emitter.on(None, handler)
        emitter.clear()

        await emitter.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.JOINED,
            chat_id=1,
        ))

        assert len(received) == 0
