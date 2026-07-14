"""
test_resource_manager.py

Tests for the ResourceManager — the memory leak prevention component.
"""

import asyncio
import pytest

from bot.services.media.exceptions import ResourceLimitExceededError
from bot.services.media.media_types import MediaLimits
from bot.services.media.player.mock_player import MockPlayer
from bot.services.media.resource_manager import ResourceManager


class TestResourceManager:

    @pytest.mark.asyncio
    async def test_register_and_get(self):
        rm = ResourceManager()
        player = MockPlayer()

        await rm.register(chat_id=123, player=player)

        retrieved = await rm.get(123)
        assert retrieved is player

    @pytest.mark.asyncio
    async def test_unregister_disposes(self):
        rm = ResourceManager()
        player = MockPlayer()

        await rm.register(chat_id=123, player=player)
        await rm.unregister(chat_id=123)

        # Player should be disposed
        assert player.is_playing() is False
        # And removed from tracking
        assert await rm.get(123) is None

    @pytest.mark.asyncio
    async def test_unregister_when_not_registered(self):
        """Should be a safe no-op."""
        rm = ResourceManager()
        await rm.unregister(chat_id=999)  # Should not raise

    @pytest.mark.asyncio
    async def test_concurrent_limit_enforced(self):
        rm = ResourceManager(limits=MediaLimits(max_concurrent_streams=2))

        await rm.register(1, MockPlayer())
        await rm.register(2, MockPlayer())

        with pytest.raises(ResourceLimitExceededError):
            await rm.register(3, MockPlayer())

    @pytest.mark.asyncio
    async def test_register_replaces_existing(self):
        rm = ResourceManager()
        old_player = MockPlayer()
        new_player = MockPlayer()

        await rm.register(123, old_player)
        await rm.register(123, new_player)

        retrieved = await rm.get(123)
        assert retrieved is new_player

    @pytest.mark.asyncio
    async def test_cleanup_finished_removes_idle_players(self):
        rm = ResourceManager()

        # A finished player (not playing, not paused)
        finished = MockPlayer()
        await rm.register(1, finished)

        # An active player
        active = MockPlayer()
        from bot.services.media.media_source import MediaInfo, MediaSource
        from bot.services.media.media_types import MediaType, MediaQuality
        info = MediaInfo(
            source=MediaSource.from_file('test.mp3', title='Test'),
            duration_seconds=10,
            size_bytes=1000,
            media_type=MediaType.AUDIO,
        )
        await active.start(info, MediaQuality.MEDIUM)
        await rm.register(2, active)

        cleaned = await rm.cleanup_finished()
        assert cleaned == 1
        assert await rm.get(1) is None
        assert await rm.get(2) is not None

        await active.stop()

    @pytest.mark.asyncio
    async def test_cleanup_all_disposes_everything(self):
        rm = ResourceManager()
        p1 = MockPlayer()
        p2 = MockPlayer()

        await rm.register(1, p1)
        await rm.register(2, p2)

        await rm.cleanup_all()

        assert rm.active_count == 0
        assert await rm.get(1) is None
        assert await rm.get(2) is None

    @pytest.mark.asyncio
    async def test_get_stats(self):
        rm = ResourceManager(limits=MediaLimits(max_concurrent_streams=5))
        await rm.register(1, MockPlayer())
        await rm.register(2, MockPlayer())

        stats = rm.get_stats()
        assert stats['active_players'] == 2
        assert stats['max_allowed'] == 5
        assert set(stats['chat_ids']) == {1, 2}

    @pytest.mark.asyncio
    async def test_periodic_cleanup_starts_and_stops(self):
        rm = ResourceManager()
        await rm.start_periodic_cleanup(interval_seconds=0.1)

        assert rm._cleanup_task is not None

        await rm.cleanup_all()
        assert rm._cleanup_task is None or rm._cleanup_task.done()

    @pytest.mark.asyncio
    async def test_register_after_shutdown_raises(self):
        rm = ResourceManager()
        await rm.cleanup_all()

        with pytest.raises(RuntimeError, match='stopped'):
            await rm.register(1, MockPlayer())

    @pytest.mark.asyncio
    async def test_active_count(self):
        rm = ResourceManager()
        assert rm.active_count == 0

        await rm.register(1, MockPlayer())
        assert rm.active_count == 1

        await rm.unregister(1)
        assert rm.active_count == 0
