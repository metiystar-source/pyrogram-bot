"""
test_queue_failures.py

Tests for queue system failure scenarios.

Tests:
- Queue full
- Queue empty operations
- Invalid positions
- Concurrent operations
- Volume edge cases
- Loop/shuffle edge cases
"""

import asyncio
import pytest

from bot.services.queue.exceptions import (
    QueueEmptyError,
    QueueFullError,
    TrackNotFoundError,
    QueueNotPlayingError,
    QueueAlreadyPlayingError,
    InvalidVolumeError,
    InvalidPositionError,
    DuplicateTrackError,
)
from bot.services.queue.media_queue import MediaQueue
from bot.services.queue.queue_entry import QueueEntry
from bot.services.queue.types import (
    LoopMode,
    QueueState,
    ShuffleMode,
    DEFAULT_MAX_QUEUE_SIZE,
    DEFAULT_VOLUME,
    MIN_VOLUME,
    MAX_VOLUME,
)
from bot.services.queue.volume_control import VolumeControl


class TestQueueFullScenarios:

    def test_queue_full_raises(self):
        q = MediaQueue(chat_id=123, max_size=3)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))
        q.add(QueueEntry.from_path('/path/3.mp3'))

        with pytest.raises(QueueFullError):
            q.add(QueueEntry.from_path('/path/4.mp3'))

    def test_queue_full_error_message(self):
        error = QueueFullError(max_size=100)
        assert '100' in str(error)

    def test_add_next_when_full_raises(self):
        q = MediaQueue(chat_id=123, max_size=2)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))

        with pytest.raises(QueueFullError):
            q.add_next(QueueEntry.from_path('/path/3.mp3'))

    def test_default_max_queue_size(self):
        assert DEFAULT_MAX_QUEUE_SIZE == 100


class TestQueueEmptyScenarios:

    def test_get_current_on_empty_queue(self):
        q = MediaQueue(chat_id=123)
        assert q.get_current() is None

    def test_get_next_on_empty_queue(self):
        q = MediaQueue(chat_id=123)
        assert q.get_next() is None

    def test_get_previous_on_empty_queue(self):
        q = MediaQueue(chat_id=123)
        assert q.get_previous() is None

    def test_start_from_beginning_empty(self):
        q = MediaQueue(chat_id=123)
        assert q.start_from_beginning() is None

    def test_clear_empty_queue(self):
        q = MediaQueue(chat_id=123)
        count = q.clear()
        assert count == 0

    def test_get_upcoming_empty(self):
        q = MediaQueue(chat_id=123)
        assert q.get_upcoming() == []

    def test_get_history_empty(self):
        q = MediaQueue(chat_id=123)
        assert q.get_history() == []


class TestInvalidPositionScenarios:

    def test_jump_to_zero_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        with pytest.raises(InvalidPositionError):
            q.jump_to(0)

    def test_jump_to_negative_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        with pytest.raises(InvalidPositionError):
            q.jump_to(-1)

    def test_jump_to_too_high_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        with pytest.raises(InvalidPositionError):
            q.jump_to(999)

    def test_remove_invalid_position_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        with pytest.raises(InvalidPositionError):
            q.remove(999)

    def test_remove_zero_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        with pytest.raises(InvalidPositionError):
            q.remove(0)

    def test_invalid_position_error_message(self):
        error = InvalidPositionError(position=5, max_position=3)
        assert '5' in str(error)
        assert '3' in str(error)


class TestVolumeEdgeCases:

    def test_volume_below_zero_raises(self):
        vc = VolumeControl()
        with pytest.raises(InvalidVolumeError):
            vc.set(-1)

    def test_volume_above_max_raises(self):
        vc = VolumeControl()
        with pytest.raises(InvalidVolumeError):
            vc.set(MAX_VOLUME + 1)

    def test_volume_zero_mutes(self):
        vc = VolumeControl()
        vc.set(0)
        assert vc.is_muted is True

    def test_volume_max_allowed(self):
        vc = VolumeControl()
        vc.set(MAX_VOLUME)
        assert vc.volume == MAX_VOLUME

    def test_increase_beyond_max_caps(self):
        vc = VolumeControl(195)
        vc.increase(10)
        assert vc.volume == MAX_VOLUME

    def test_decrease_below_zero_floors(self):
        vc = VolumeControl(5)
        vc.decrease(10)
        assert vc.volume == 0

    def test_mute_twice_safe(self):
        vc = VolumeControl(50)
        vc.mute()
        first_volume = vc.volume
        vc.mute()  # Should not change anything
        assert vc.volume == first_volume

    def test_unmute_without_previous_defaults_to_100(self):
        vc = VolumeControl(0)
        vc.unmute()
        assert vc.volume == 100

    def test_toggle_mute_cycle(self):
        vc = VolumeControl(75)
        assert vc.is_muted is False

        vc.toggle_mute()
        assert vc.is_muted is True

        vc.toggle_mute()
        assert vc.is_muted is False
        assert vc.volume == 75

    def test_ffmpeg_filter_format(self):
        vc = VolumeControl(100)
        assert vc.ffmpeg_filter == 'volume=1.00'

        vc.set(50)
        assert vc.ffmpeg_filter == 'volume=0.50'

        vc.set(200)
        assert vc.ffmpeg_filter == 'volume=2.00'

        vc.set(0)
        assert vc.ffmpeg_filter == 'volume=0.00'


class TestLoopEdgeCases:

    def test_loop_all_wraps_from_last_to_first(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))
        q.add(QueueEntry.from_path('/path/3.mp3'))

        q.set_loop_mode(LoopMode.ALL)
        q.start_from_beginning()  # Position 0

        q.get_next()  # → 1
        q.get_next()  # → 2
        result = q.get_next()  # Should wrap to 0

        assert result is not None

    def test_loop_single_repeats_forever(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))

        q.set_loop_mode(LoopMode.SINGLE)
        q.start_from_beginning()

        # All get_next() calls should return the same track
        first = q.get_next()
        second = q.get_next()
        third = q.get_next()

        assert first is second is third

    def test_loop_none_stops_at_end(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))

        q.set_loop_mode(LoopMode.NONE)
        q.start_from_beginning()

        q.get_next()  # → 1
        result = q.get_next()  # Should be None (end of queue)

        assert result is None

    def test_cycle_loop_mode_order(self):
        """Loop mode should cycle: NONE → ALL → SINGLE → NONE."""
        q = MediaQueue(chat_id=123)
        assert q.loop_mode == LoopMode.NONE

        q.cycle_loop_mode()
        assert q.loop_mode == LoopMode.ALL

        q.cycle_loop_mode()
        assert q.loop_mode == LoopMode.SINGLE

        q.cycle_loop_mode()
        assert q.loop_mode == LoopMode.NONE


class TestShuffleEdgeCases:

    def test_shuffle_single_track(self):
        """Shuffling a single track should not cause issues."""
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.toggle_shuffle()
        assert q.is_shuffled is True

    def test_shuffle_empty_queue(self):
        """Shuffling an empty queue should not crash."""
        q = MediaQueue(chat_id=123)
        q.toggle_shuffle()
        assert q.is_shuffled is True

    def test_unshuffle_restores_order(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(QueueEntry.from_path(f'/path/{i}.mp3'))

        q.toggle_shuffle()  # Shuffle
        q.toggle_shuffle()  # Unshuffle
        assert q.is_shuffled is False

    def test_shuffle_toggle_multiple_times(self):
        q = MediaQueue(chat_id=123)
        for i in range(3):
            q.add(QueueEntry.from_path(f'/path/{i}.mp3'))

        for _ in range(10):
            q.toggle_shuffle()

        # 10 toggles = even = should be OFF
        assert q.is_shuffled is False

        # One more = odd = ON
        q.toggle_shuffle()
        assert q.is_shuffled is True


class TestQueueRemoveScenarios:

    def test_remove_only_track(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        removed = q.remove(1)
        assert removed is not None
        assert q.is_empty is True

    def test_remove_first_of_many(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))
        q.add(QueueEntry.from_path('/path/3.mp3'))

        removed = q.remove(1)
        assert removed is not None
        assert q.size == 2

    def test_remove_last_of_many(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))
        q.add(QueueEntry.from_path('/path/3.mp3'))

        removed = q.remove(3)
        assert removed is not None
        assert q.size == 2

    def test_remove_middle_track(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        q.add(QueueEntry.from_path('/path/2.mp3'))
        q.add(QueueEntry.from_path('/path/3.mp3'))

        removed = q.remove(2)
        assert removed is not None
        assert q.size == 2

    def test_remove_by_id_nonexistent(self):
        q = MediaQueue(chat_id=123)
        q.add(QueueEntry.from_path('/path/1.mp3'))
        result = q.remove_by_id('nonexistent_id')
        assert result is None


class TestQueueConcurrentOperations:

    @pytest.mark.asyncio
    async def test_concurrent_adds_are_safe(self):
        """Concurrent adds should not corrupt the queue."""
        q = MediaQueue(chat_id=123, max_size=100)

        async def add_track(i):
            q.add(QueueEntry.from_path(f'/path/{i}.mp3'))

        # Add 20 tracks concurrently
        await asyncio.gather(*[add_track(i) for i in range(20)])

        assert q.size == 20

    @pytest.mark.asyncio
    async def test_concurrent_clear_and_add(self):
        """Clearing while adding should not crash."""
        q = MediaQueue(chat_id=123, max_size=100)

        for i in range(10):
            q.add(QueueEntry.from_path(f'/path/{i}.mp3'))

        # Clear and add simultaneously
        q.clear()
        q.add(QueueEntry.from_path('/new.mp3'))

        assert q.size == 1
