"""
test_stream_sink.py

Tests for the streaming sink system.

Tests:
- IStreamSink is abstract
- MockStreamSink send/receive/stats
- AdapterStreamSink lifecycle management
- Factory selection logic
- PyTgCallsStreamSink (when pytgcalls not available, should fail gracefully)
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.services.media.streaming.stream_sink_interface import IStreamSink
from bot.services.media.streaming.mock_stream_sink import MockStreamSink
from bot.services.media.streaming.adapter_stream_sink import AdapterStreamSink
from bot.services.media.streaming.factory import create_stream_sink


class TestIStreamSinkAbstract:

    def test_cannot_instantiate_abstract(self):
        """IStreamSink is abstract and should not be instantiable."""
        with pytest.raises(TypeError):
            IStreamSink()


class TestMockStreamSink:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        sink = MockStreamSink()
        assert sink.is_active(123) is False

        await sink.start(123)
        assert sink.is_active(123) is True

        await sink.stop(123)
        assert sink.is_active(123) is False

    @pytest.mark.asyncio
    async def test_send_counts_bytes(self):
        sink = MockStreamSink()
        await sink.start(123)

        await sink.send(123, b'x' * 1024)
        await sink.send(123, b'y' * 2048)

        stats = sink.get_stats(123)
        assert stats['total_bytes'] == 3072
        assert stats['total_chunks'] == 2

    @pytest.mark.asyncio
    async def test_send_without_start_auto_starts(self):
        """send() should auto-start if not started."""
        sink = MockStreamSink()

        await sink.send(123, b'data')

        assert sink.is_active(123) is True
        stats = sink.get_stats(123)
        assert stats['total_bytes'] == 4

    @pytest.mark.asyncio
    async def test_stop_cleans_up(self):
        sink = MockStreamSink()
        await sink.start(123)
        await sink.send(123, b'data')

        await sink.stop(123)
        assert sink.is_active(123) is False

    @pytest.mark.asyncio
    async def test_multiple_chats_independent(self):
        sink = MockStreamSink()

        await sink.start(111)
        await sink.send(111, b'data1')

        await sink.start(222)
        await sink.send(222, b'data2')

        assert sink.get_stats(111)['total_bytes'] == 5
        assert sink.get_stats(222)['total_bytes'] == 5

    @pytest.mark.asyncio
    async def test_get_all_stats(self):
        sink = MockStreamSink()
        await sink.start(111)
        await sink.send(111, b'data')
        await sink.start(222)
        await sink.send(222, b'data')

        all_stats = sink.get_all_stats()
        assert 111 in all_stats
        assert 222 in all_stats

    @pytest.mark.asyncio
    async def test_reset_clears_all(self):
        sink = MockStreamSink()
        await sink.start(123)
        await sink.send(123, b'data')

        sink.reset()

        assert sink.is_active(123) is False
        assert sink.get_stats(123)['total_bytes'] == 0

    @pytest.mark.asyncio
    async def test_double_start_is_safe(self):
        sink = MockStreamSink()
        await sink.start(123)
        await sink.start(123)  # Should not raise
        assert sink.is_active(123) is True

    @pytest.mark.asyncio
    async def test_stop_nonexistent_is_safe(self):
        sink = MockStreamSink()
        await sink.stop(999)  # Should not raise


class TestAdapterStreamSink:

    @pytest.mark.asyncio
    async def test_get_callback_returns_callable(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()
        assert callable(callback)

    @pytest.mark.asyncio
    async def test_callback_auto_starts_on_first_send(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()

        # First send should auto-start
        await callback(123, b'audio data')

        assert mock_sink.is_active(123) is True
        assert mock_sink.get_stats(123)['total_bytes'] == 10

    @pytest.mark.asyncio
    async def test_callback_does_not_re_start(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()

        await callback(123, b'first')  # 5 bytes
        await callback(123, b'second')  # 6 bytes

        # Should have sent both chunks
        stats = mock_sink.get_stats(123)
        assert stats['total_bytes'] == 11
        assert stats['total_chunks'] == 2

    @pytest.mark.asyncio
    async def test_event_handler_stops_on_finished(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()
        handler = adapter.get_event_handler()

        # Start streaming
        await callback(123, b'data')
        assert adapter.is_active(123) is True

        # Simulate track finished event
        await handler({
            'event_type': 'finished',
            'chat_id': 123,
        })

        assert adapter.is_active(123) is False
        assert mock_sink.is_active(123) is False

    @pytest.mark.asyncio
    async def test_event_handler_stops_on_stopped(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()
        handler = adapter.get_event_handler()

        await callback(123, b'data')
        assert adapter.is_active(123) is True

        await handler({'event_type': 'stopped', 'chat_id': 123})
        assert adapter.is_active(123) is False

    @pytest.mark.asyncio
    async def test_event_handler_stops_on_error(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()
        handler = adapter.get_event_handler()

        await callback(123, b'data')
        assert adapter.is_active(123) is True

        await handler({'event_type': 'error', 'chat_id': 123})
        assert adapter.is_active(123) is False

    @pytest.mark.asyncio
    async def test_event_handler_ignores_other_events(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()
        handler = adapter.get_event_handler()

        await callback(123, b'data')
        assert adapter.is_active(123) is True

        # Non-terminal events should NOT stop the stream
        await handler({'event_type': 'started', 'chat_id': 123})
        await handler({'event_type': 'state_changed', 'chat_id': 123})

        assert adapter.is_active(123) is True

    @pytest.mark.asyncio
    async def test_event_handler_ignores_missing_chat_id(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        handler = adapter.get_event_handler()

        # Should not raise
        await handler({'event_type': 'finished'})

    @pytest.mark.asyncio
    async def test_stop_all(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()

        # Start multiple chats
        await callback(111, b'data')
        await callback(222, b'data')
        await callback(333, b'data')

        assert adapter.is_active(111) is True
        assert adapter.is_active(222) is True
        assert adapter.is_active(333) is True

        await adapter.stop_all()

        assert adapter.is_active(111) is False
        assert adapter.is_active(222) is False
        assert adapter.is_active(333) is False

    @pytest.mark.asyncio
    async def test_callback_handles_send_error(self):
        """If sink.send() raises, callback should not crash."""
        mock_sink = MagicMock(spec=IStreamSink)
        mock_sink.start = AsyncMock()
        mock_sink.send = AsyncMock(side_effect=RuntimeError('Send failed'))
        mock_sink.stop = AsyncMock()

        adapter = AdapterStreamSink(mock_sink)
        callback = adapter.get_callback()

        # Should not raise
        await callback(123, b'data')

    @pytest.mark.asyncio
    async def test_callback_handles_start_error(self):
        """If sink.start() raises, callback should not crash."""
        mock_sink = MagicMock(spec=IStreamSink)
        mock_sink.start = AsyncMock(side_effect=RuntimeError('Start failed'))
        mock_sink.send = AsyncMock()
        mock_sink.stop = AsyncMock()

        adapter = AdapterStreamSink(mock_sink)
        callback = adapter.get_callback()

        # Should not raise, but should not call send either
        await callback(123, b'data')
        mock_sink.send.assert_not_called()

    def test_sink_property(self):
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)
        assert adapter.sink is mock_sink


class TestStreamSinkFactory:

    def test_create_with_force_mock(self):
        sink = create_stream_sink(force_mock=True)
        assert isinstance(sink, MockStreamSink)

    @pytest.mark.asyncio
    async def test_create_without_pytgcalls_returns_mock(self):
        """When pytgcalls is not installed, should return Mock."""
        import bot.services.media.streaming.pytgcalls_stream_sink as pss
        with patch.object(pss, '_is_pytgcalls_available', return_value=False):
            sink = create_stream_sink()
            assert isinstance(sink, MockStreamSink)

    def test_create_returns_i_stream_sink(self):
        sink = create_stream_sink(force_mock=True)
        assert isinstance(sink, IStreamSink)


class TestIntegrationAdapterWithMediaPlayer:

    @pytest.mark.asyncio
    async def test_full_lifecycle(self):
        """Test the full: create → start → send → stop lifecycle."""
        mock_sink = MockStreamSink()
        adapter = AdapterStreamSink(mock_sink)

        callback = adapter.get_callback()
        handler = adapter.get_event_handler()

        chat_id = 12345

        # 1. Simulate playback start
        await handler({'event_type': 'started', 'chat_id': chat_id})

        # 2. Simulate audio chunks
        for i in range(10):
            await callback(chat_id, f'chunk_{i}'.encode())

        # 3. Verify stats
        stats = mock_sink.get_stats(chat_id)
        assert stats['active'] is True
        assert stats['total_chunks'] == 10
        assert stats['total_bytes'] > 0

        # 4. Simulate playback finish
        await handler({'event_type': 'finished', 'chat_id': chat_id})

        # 5. Verify cleanup
        assert adapter.is_active(chat_id) is False
        assert mock_sink.is_active(chat_id) is False
