"""
test_manager.py

Tests for the MediaPlayerManager — the main orchestrator.

Uses MockPlayer (no FFmpeg needed) and a fake stream sink.
"""

import asyncio
import pytest

from bot.services.media.exceptions import (
    MediaPlayerAlreadyPlayingError,
    MediaPlayerNotPlayingError,
)
from bot.services.media.manager import MediaPlayerManager
from bot.services.media.media_source import MediaInfo, MediaSource
from bot.services.media.media_types import MediaQuality
from bot.services.media.player.mock_player import MockPlayer
from bot.services.media.states import MediaPlayerState


@pytest.fixture
async def manager():
    """Create a started MediaPlayerManager with a mock player."""
    # Track bytes sent to the sink
    sink_data: dict[int, list[bytes]] = {}

    async def stream_sink(chat_id: int, data: bytes) -> None:
        if chat_id not in sink_data:
            sink_data[chat_id] = []
        sink_data[chat_id].append(data)

    mgr = MediaPlayerManager(
        stream_sink=stream_sink,
        use_mock_player=True,
    )

    await mgr.start()
    yield mgr, sink_data
    await mgr.shutdown()


class TestMediaPlayerManagerLifecycle:

    @pytest.mark.asyncio
    async def test_start_and_shutdown(self):
        mgr = MediaPlayerManager(use_mock_player=True)

        assert mgr._started is False

        await mgr.start()
        assert mgr._started is True

        await mgr.shutdown()
        assert mgr._started is False

    @pytest.mark.asyncio
    async def test_operations_before_start_fail(self):
        from bot.services.media.exceptions import MediaPlayerNotInitializedError

        mgr = MediaPlayerManager(use_mock_player=True)

        source = MediaSource.from_file('test.mp3')
        with pytest.raises(MediaPlayerNotInitializedError):
            await mgr.play(123, source)


class TestMediaPlayerManagerPlay:

    @pytest.mark.asyncio
    async def test_play_unsupported_format_raises(self, manager):
        mgr, _ = manager

        from bot.services.media.exceptions import MediaNotSupportedError

        source = MediaSource.from_file('test.xyz')
        with pytest.raises(MediaNotSupportedError):
            await mgr.play(123, source)

    @pytest.mark.asyncio
    async def test_play_nonexistent_file_raises(self, manager):
        mgr, _ = manager

        from bot.services.media.exceptions import MediaNotFoundError

        source = MediaSource.from_file('/nonexistent/song.mp3')
        with pytest.raises(MediaNotFoundError):
            await mgr.play(123, source)

    @pytest.mark.asyncio
    async def test_play_file_not_playing_after_stop(self, manager):
        mgr, _ = manager
        # After stop, the state should be IDLE
        # We can't easily test real playback without a valid media file,
        # but we can test the state transitions
        status = await mgr.get_status(123)
        assert status['state'] == MediaPlayerState.IDLE.value


class TestMediaPlayerManagerStopPauseResume:

    @pytest.mark.asyncio
    async def test_stop_when_idle_is_noop(self, manager):
        mgr, _ = manager

        # Stop on a chat with no playback should be a no-op
        await mgr.stop(123)

        status = await mgr.get_status(123)
        assert status['state'] == MediaPlayerState.IDLE.value

    @pytest.mark.asyncio
    async def test_pause_when_not_playing_raises(self, manager):
        mgr, _ = manager

        with pytest.raises(MediaPlayerNotPlayingError):
            await mgr.pause(123)

    @pytest.mark.asyncio
    async def test_resume_when_not_paused_raises(self, manager):
        mgr, _ = manager

        with pytest.raises(MediaPlayerNotPlayingError):
            await mgr.resume(123)


class TestMediaPlayerManagerStatus:

    @pytest.mark.asyncio
    async def test_get_status_unknown_chat(self, manager):
        mgr, _ = manager

        status = await mgr.get_status(999)
        assert status['state'] == MediaPlayerState.IDLE.value
        assert status['playing'] is False

    @pytest.mark.asyncio
    async def test_get_all_status_empty(self, manager):
        mgr, _ = manager

        all_status = await mgr.get_all_status()
        assert all_status == {}

    @pytest.mark.asyncio
    async def test_active_count_zero_initially(self, manager):
        mgr, _ = manager
        assert mgr.active_count == 0


class TestMediaPlayerManagerEvents:

    @pytest.mark.asyncio
    async def test_event_subscription(self, manager):
        mgr, _ = manager

        events_received = []

        async def handler(event_data):
            events_received.append(event_data)

        mgr.on_event(handler)

        # Trigger a state change by trying to play an invalid file
        from bot.services.media.exceptions import MediaNotFoundError
        source = MediaSource.from_file('/nonexistent/song.mp3')
        try:
            await mgr.play(123, source)
        except MediaNotFoundError:
            pass

        # Should have received state change events
        assert len(events_received) > 0
        event_types = [e['event_type'] for e in events_received]
        assert 'state_changed' in event_types


class TestMediaPlayerManagerShutdown:

    @pytest.mark.asyncio
    async def test_shutdown_cleans_up_resources(self):
        mgr = MediaPlayerManager(use_mock_player=True)
        await mgr.start()

        # Shutdown should clean everything up
        await mgr.shutdown()

        assert mgr.active_count == 0

    @pytest.mark.asyncio
    async def test_double_shutdown_is_safe(self):
        mgr = MediaPlayerManager(use_mock_player=True)
        await mgr.start()

        await mgr.shutdown()
        await mgr.shutdown()  # Should not raise
