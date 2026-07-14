"""
test_mock_player.py

Tests for the MockPlayer implementation.
"""

import asyncio
import pytest

from bot.services.media.media_source import MediaInfo, MediaSource
from bot.services.media.media_types import MediaType, MediaQuality
from bot.services.media.player.mock_player import MockPlayer


def _make_media_info(duration: float = 2.0) -> MediaInfo:
    return MediaInfo(
        source=MediaSource.from_file('test.mp3', title='Test'),
        duration_seconds=duration,
        size_bytes=1000,
        media_type=MediaType.AUDIO,
    )


class TestMockPlayer:

    @pytest.mark.asyncio
    async def test_start_and_stop(self):
        player = MockPlayer()
        info = _make_media_info()

        await player.start(info, MediaQuality.MEDIUM)
        assert player.is_playing() is True

        await player.stop()
        assert player.is_playing() is False

    @pytest.mark.asyncio
    async def test_pause_and_resume(self):
        player = MockPlayer()
        info = _make_media_info()

        await player.start(info, MediaQuality.MEDIUM)
        assert player.is_paused() is False

        await player.pause()
        assert player.is_paused() is True
        assert player.is_playing() is False

        await player.resume()
        assert player.is_paused() is False
        assert player.is_playing() is True

    @pytest.mark.asyncio
    async def test_read_chunk_produces_data(self):
        player = MockPlayer()
        info = _make_media_info(duration=1.0)

        await player.start(info, MediaQuality.MEDIUM)

        chunks = []
        async for chunk in player.read_chunk():
            chunks.append(chunk)

        assert len(chunks) > 0
        assert all(isinstance(c, bytes) for c in chunks)
        assert player.chunks_produced > 0

        await player.stop()

    @pytest.mark.asyncio
    async def test_read_chunk_when_not_started(self):
        player = MockPlayer()

        chunks = []
        async for chunk in player.read_chunk():
            chunks.append(chunk)

        assert len(chunks) == 0

    @pytest.mark.asyncio
    async def test_get_position_seconds(self):
        player = MockPlayer()
        info = _make_media_info()

        await player.start(info, MediaQuality.MEDIUM)

        # Position should be near 0 right after start
        pos = await player.get_position_seconds()
        assert pos >= 0.0
        assert pos < 1.0

        await asyncio.sleep(0.1)

        # Position should have advanced
        pos2 = await player.get_position_seconds()
        assert pos2 >= pos

        await player.stop()

    @pytest.mark.asyncio
    async def test_dispose(self):
        player = MockPlayer()
        info = _make_media_info()

        await player.start(info, MediaQuality.MEDIUM)
        await player.dispose()

        assert player.is_playing() is False
        assert player.is_paused() is False

    @pytest.mark.asyncio
    async def test_dispose_is_idempotent(self):
        player = MockPlayer()
        await player.dispose()
        await player.dispose()  # Should not raise

    @pytest.mark.asyncio
    async def test_pause_when_not_playing(self):
        player = MockPlayer()
        # Pause without starting — should be a no-op
        await player.pause()
        assert player.is_paused() is False

    @pytest.mark.asyncio
    async def test_resume_when_not_paused(self):
        player = MockPlayer()
        info = _make_media_info()

        await player.start(info, MediaQuality.MEDIUM)
        await player.resume()  # Should be a no-op
        assert player.is_paused() is False

        await player.stop()

    @pytest.mark.asyncio
    async def test_simulated_failure(self):
        player = MockPlayer(simulate_failure=True)
        info = _make_media_info()

        await player.start(info, MediaQuality.MEDIUM)

        with pytest.raises(RuntimeError, match='Simulated'):
            async for _ in player.read_chunk():
                pass

    @pytest.mark.asyncio
    async def test_async_context_manager(self):
        player = MockPlayer()
        info = _make_media_info()

        async with player:
            await player.start(info, MediaQuality.MEDIUM)
            assert player.is_playing() is True

        # After context exit, player should be disposed
        assert player.is_playing() is False
