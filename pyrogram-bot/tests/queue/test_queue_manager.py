"""
test_queue_manager.py

Tests for QueueManager — the orchestrator.

Uses MockPlayer internally (no FFmpeg needed).
"""

import asyncio
import os
import pytest

from bot.services.media.manager import MediaPlayerManager
from bot.services.queue.exceptions import (
    QueueEmptyError,
    QueueNotInitializedError,
    QueueNotPlayingError,
)
from bot.services.queue.queue_manager import QueueManager
from bot.services.queue.types import LoopMode, QueueState, ShuffleMode


# Path to test audio fixture
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
TEST_MP3 = os.path.join(FIXTURES_DIR, 'test_tone.mp3')


@pytest.fixture
async def setup():
    """Create a started QueueManager with mock MediaPlayerManager."""
    mp_manager = MediaPlayerManager(use_mock_player=True)
    await mp_manager.start()

    qm = QueueManager(media_player_manager=mp_manager)
    await qm.start()

    yield qm, mp_manager

    await qm.shutdown()
    await mp_manager.shutdown()


class TestQueueManagerLifecycle:

    @pytest.mark.asyncio
    async def test_start_and_shutdown(self):
        mp = MediaPlayerManager(use_mock_player=True)
        await mp.start()

        qm = QueueManager(media_player_manager=mp)
        assert qm._started is False

        await qm.start()
        assert qm._started is True

        await qm.shutdown()
        assert qm._started is False

        await mp.shutdown()

    @pytest.mark.asyncio
    async def test_operations_before_start_fail(self):
        mp = MediaPlayerManager(use_mock_player=True)
        await mp.start()

        qm = QueueManager(media_player_manager=mp)
        with pytest.raises(QueueNotInitializedError):
            await qm.add_track(123, TEST_MP3)

        await mp.shutdown()


class TestQueueManagerAddTrack:

    @pytest.mark.asyncio
    async def test_add_track(self, setup):
        qm, _ = setup
        pos = await qm.add_track(123, TEST_MP3, title='Test Song')
        assert pos == 1
        assert qm.get_queue(123).size == 1

    @pytest.mark.asyncio
    async def test_add_multiple_tracks(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        await qm.add_track(123, TEST_MP3, title='Song 3')
        assert qm.get_queue(123).size == 3

    @pytest.mark.asyncio
    async def test_add_track_to_different_chats(self, setup):
        qm, _ = setup
        await qm.add_track(111, TEST_MP3, title='Song 1')
        await qm.add_track(222, TEST_MP3, title='Song 2')
        assert qm.get_queue(111).size == 1
        assert qm.get_queue(222).size == 1

    @pytest.mark.asyncio
    async def test_add_next(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        # When not playing, add_next adds to the end (position 3)
        pos = await qm.add_next(123, TEST_MP3, title='Song 1.5')
        assert pos == 3


class TestQueueManagerPlayback:

    @pytest.mark.asyncio
    async def test_play_empty_queue_raises(self, setup):
        qm, _ = setup
        with pytest.raises(QueueEmptyError):
            await qm.play(123)

    @pytest.mark.asyncio
    async def test_play_with_tracks(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Test Song')
        await qm.play(123)
        assert qm.get_queue(123).state == QueueState.PLAYING

    @pytest.mark.asyncio
    async def test_pause_and_resume(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Test Song')
        await qm.play(123)
        await qm.pause(123)
        assert qm.get_queue(123).state == QueueState.PAUSED
        await qm.resume(123)
        assert qm.get_queue(123).state == QueueState.PLAYING

    @pytest.mark.asyncio
    async def test_pause_when_not_playing_raises(self, setup):
        qm, _ = setup
        with pytest.raises(QueueNotPlayingError):
            await qm.pause(123)

    @pytest.mark.asyncio
    async def test_resume_when_not_paused_raises(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Test Song')
        await qm.play(123)
        with pytest.raises(QueueNotPlayingError):
            await qm.resume(123)

    @pytest.mark.asyncio
    async def test_stop(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Test Song')
        await qm.play(123)
        await qm.stop(123)
        assert qm.get_queue(123).state == QueueState.IDLE

    @pytest.mark.asyncio
    async def test_stop_resets_position(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        await qm.play(123)
        await qm.skip(123)
        await qm.stop(123)
        assert qm.get_queue(123).current_position == -1


class TestQueueManagerSkipPrevious:

    @pytest.mark.asyncio
    async def test_skip(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        await qm.play(123)
        nxt = await qm.skip(123)
        assert nxt is not None
        assert nxt.display_title == 'Song 2'

    @pytest.mark.asyncio
    async def test_skip_at_end_returns_none(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.play(123)
        nxt = await qm.skip(123)
        assert nxt is None

    @pytest.mark.asyncio
    async def test_previous(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        await qm.play(123)
        await qm.skip(123)
        prev = await qm.previous(123)
        assert prev is not None
        assert prev.display_title == 'Song 1'

    @pytest.mark.asyncio
    async def test_jump_to(self, setup):
        qm, _ = setup
        for i in range(5):
            await qm.add_track(123, TEST_MP3, title=f'Song {i+1}')
        await qm.play(123)
        entry = await qm.jump_to(123, 3)
        assert entry is not None
        assert entry.display_title == 'Song 3'


class TestQueueManagerLoopShuffle:

    @pytest.mark.asyncio
    async def test_set_loop_mode(self, setup):
        qm, _ = setup
        await qm.set_loop_mode(123, LoopMode.ALL)
        assert qm.get_queue(123).loop_mode == LoopMode.ALL

    @pytest.mark.asyncio
    async def test_cycle_loop_mode(self, setup):
        qm, _ = setup
        mode = await qm.cycle_loop_mode(123)
        assert mode == LoopMode.ALL
        mode = await qm.cycle_loop_mode(123)
        assert mode == LoopMode.SINGLE

    @pytest.mark.asyncio
    async def test_toggle_shuffle(self, setup):
        qm, _ = setup
        for i in range(5):
            await qm.add_track(123, TEST_MP3, title=f'Song {i+1}')
        mode = await qm.toggle_shuffle(123)
        assert mode == ShuffleMode.ON

    @pytest.mark.asyncio
    async def test_set_shuffle(self, setup):
        qm, _ = setup
        for i in range(5):
            await qm.add_track(123, TEST_MP3, title=f'Song {i+1}')
        await qm.set_shuffle(123, ShuffleMode.ON)
        assert qm.get_queue(123).is_shuffled is True


class TestQueueManagerVolume:

    @pytest.mark.asyncio
    async def test_set_volume(self, setup):
        qm, _ = setup
        vol = await qm.set_volume(123, 75)
        assert vol == 75
        assert qm.get_queue(123).volume.volume == 75

    @pytest.mark.asyncio
    async def test_increase_volume(self, setup):
        qm, _ = setup
        await qm.set_volume(123, 50)
        vol = await qm.increase_volume(123, 10)
        assert vol == 60

    @pytest.mark.asyncio
    async def test_decrease_volume(self, setup):
        qm, _ = setup
        await qm.set_volume(123, 50)
        vol = await qm.decrease_volume(123, 10)
        assert vol == 40

    @pytest.mark.asyncio
    async def test_mute_and_unmute(self, setup):
        qm, _ = setup
        await qm.set_volume(123, 75)
        await qm.mute(123)
        assert qm.get_queue(123).volume.is_muted is True
        vol = await qm.unmute(123)
        assert vol == 75
        assert qm.get_queue(123).volume.is_muted is False


class TestQueueManagerRemoveClear:

    @pytest.mark.asyncio
    async def test_remove_track(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        entry = await qm.remove_track(123, 1)
        assert entry is not None
        assert qm.get_queue(123).size == 1

    @pytest.mark.asyncio
    async def test_clear_queue(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        count = await qm.clear_queue(123)
        assert count == 2
        assert qm.get_queue(123).is_empty is True


class TestQueueManagerStatus:

    @pytest.mark.asyncio
    async def test_get_status_empty(self, setup):
        qm, _ = setup
        status = await qm.get_status(123)
        assert status['state'] == 'idle'
        assert status['size'] == 0

    @pytest.mark.asyncio
    async def test_get_status_with_tracks(self, setup):
        qm, _ = setup
        await qm.add_track(123, TEST_MP3, title='Test Song')
        await qm.play(123)
        status = await qm.get_status(123)
        assert status['state'] == 'playing'
        assert status['size'] == 1
        assert status['current_track'] is not None

    @pytest.mark.asyncio
    async def test_get_all_status(self, setup):
        qm, _ = setup
        await qm.add_track(111, TEST_MP3, title='Song 1')
        await qm.add_track(222, TEST_MP3, title='Song 2')
        all_status = await qm.get_all_status()
        assert 111 in all_status
        assert 222 in all_status

    @pytest.mark.asyncio
    async def test_active_count(self, setup):
        qm, _ = setup
        assert qm.active_count == 0
        await qm.add_track(123, TEST_MP3, title='Test Song')
        await qm.play(123)
        assert qm.active_count == 1


class TestQueueManagerEvents:

    @pytest.mark.asyncio
    async def test_event_subscription(self, setup):
        qm, _ = setup
        events = []

        async def handler(event_data):
            events.append(event_data)

        qm.on_event(handler)

        await qm.add_track(123, TEST_MP3, title='Test Song')

        assert len(events) > 0
        assert events[0]['event_type'] == 'track_added'

    @pytest.mark.asyncio
    async def test_volume_changed_event(self, setup):
        qm, _ = setup
        events = []

        async def handler(event_data):
            events.append(event_data)

        qm.on_event(handler)

        await qm.set_volume(123, 50)

        vol_events = [e for e in events if e['event_type'] == 'volume_changed']
        assert len(vol_events) == 1
        assert vol_events[0]['volume'] == 50


class TestQueueManagerAutoAdvance:

    @pytest.mark.asyncio
    async def test_auto_advance_on_track_finish(self, setup):
        qm, mp = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.add_track(123, TEST_MP3, title='Song 2')
        await qm.play(123)

        await qm._on_track_finished(123)

        current = qm.get_queue(123).get_current()
        assert current is not None
        assert current.display_title == 'Song 2'

    @pytest.mark.asyncio
    async def test_queue_finishes_when_exhausted(self, setup):
        qm, mp = setup
        await qm.add_track(123, TEST_MP3, title='Song 1')
        await qm.play(123)

        await qm._on_track_finished(123)

        assert qm.get_queue(123).state == QueueState.IDLE


class TestQueueManagerShutdown:

    @pytest.mark.asyncio
    async def test_shutdown_stops_all_playback(self, setup):
        qm, mp = setup
        await qm.add_track(111, TEST_MP3, title='Song 1')
        await qm.add_track(222, TEST_MP3, title='Song 2')
        await qm.play(111)
        await qm.play(222)

        assert qm.active_count == 2

        await qm.shutdown()

        assert qm.active_count == 0

    @pytest.mark.asyncio
    async def test_double_shutdown_is_safe(self, setup):
        qm, _ = setup
        await qm.shutdown()
        await qm.shutdown()
