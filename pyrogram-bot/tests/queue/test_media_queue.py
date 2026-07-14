"""
test_media_queue.py

Tests for MediaQueue — the per-chat queue.
"""

import pytest
from bot.services.queue.exceptions import (
    InvalidPositionError,
    QueueEmptyError,
    QueueFullError,
)
from bot.services.queue.media_queue import MediaQueue
from bot.services.queue.queue_entry import QueueEntry
from bot.services.queue.types import LoopMode, QueueState, ShuffleMode


def make_entry(title: str = 'Test Song') -> QueueEntry:
    return QueueEntry.from_path(f'/path/to/{title}.mp3', title=title)


class TestMediaQueueBasics:

    def test_empty_queue(self):
        q = MediaQueue(chat_id=123)
        assert q.is_empty is True
        assert q.size == 0
        assert q.state == QueueState.IDLE
        assert q.get_current() is None

    def test_add_entry(self):
        q = MediaQueue(chat_id=123)
        pos = q.add(make_entry('Song 1'))
        assert pos == 1
        assert q.size == 1
        assert q.is_empty is False

    def test_add_multiple_entries(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.add(make_entry('Song 3'))
        assert q.size == 3

    def test_queue_full_raises(self):
        q = MediaQueue(chat_id=123, max_size=2)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        with pytest.raises(QueueFullError):
            q.add(make_entry('Song 3'))

    def test_clear(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        count = q.clear()
        assert count == 2
        assert q.is_empty is True
        assert q.state == QueueState.IDLE


class TestMediaQueueNavigation:

    def test_start_from_beginning(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        entry = q.start_from_beginning()
        assert entry is not None
        assert entry.display_title == 'Song 1'
        assert q.current_position == 0

    def test_get_current(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.start_from_beginning()
        current = q.get_current()
        assert current is not None
        assert current.display_title == 'Song 1'

    def test_get_next(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.add(make_entry('Song 3'))
        q.start_from_beginning()
        nxt = q.get_next()
        assert nxt.display_title == 'Song 2'
        assert q.current_position == 1

    def test_get_next_at_end_no_loop(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.start_from_beginning()
        nxt = q.get_next()
        assert nxt is None  # Queue exhausted

    def test_get_previous(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.add(make_entry('Song 3'))
        q.start_from_beginning()
        q.get_next()  # Position 1
        q.get_next()  # Position 2
        prev = q.get_previous()
        assert prev.display_title == 'Song 2'
        assert q.current_position == 1

    def test_get_previous_at_beginning_no_loop(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.start_from_beginning()
        prev = q.get_previous()
        assert prev is None

    def test_skip_is_alias_for_get_next(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.start_from_beginning()
        entry = q.skip()
        assert entry.display_title == 'Song 2'

    def test_jump_to(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.add(make_entry('Song 3'))
        entry = q.jump_to(3)
        assert entry.display_title == 'Song 3'
        assert q.current_position == 2

    def test_jump_to_invalid_position_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        with pytest.raises(InvalidPositionError):
            q.jump_to(5)

    def test_jump_to_zero_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        with pytest.raises(InvalidPositionError):
            q.jump_to(0)


class TestMediaQueueLoop:

    def test_loop_all_wraps_around(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.set_loop_mode(LoopMode.ALL)
        q.start_from_beginning()
        # At position 0 (Song 1)
        nxt = q.get_next()  # → Song 2
        assert nxt.display_title == 'Song 2'
        nxt = q.get_next()  # Should wrap → Song 1
        assert nxt.display_title == 'Song 1'

    def test_loop_single_repeats_current(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.set_loop_mode(LoopMode.SINGLE)
        q.start_from_beginning()
        nxt = q.get_next()
        assert nxt.display_title == 'Song 1'  # Same track

    def test_cycle_loop_mode(self):
        q = MediaQueue(chat_id=123)
        assert q.loop_mode == LoopMode.NONE
        q.cycle_loop_mode()
        assert q.loop_mode == LoopMode.ALL
        q.cycle_loop_mode()
        assert q.loop_mode == LoopMode.SINGLE
        q.cycle_loop_mode()
        assert q.loop_mode == LoopMode.NONE


class TestMediaQueueShuffle:

    def test_toggle_shuffle(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(make_entry(f'Song {i+1}'))
        assert q.shuffle_mode == ShuffleMode.OFF
        q.toggle_shuffle()
        assert q.shuffle_mode == ShuffleMode.ON

    def test_toggle_shuffle_off(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(make_entry(f'Song {i+1}'))
        q.toggle_shuffle()  # On
        q.toggle_shuffle()  # Off
        assert q.shuffle_mode == ShuffleMode.OFF

    def test_set_shuffle_on(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(make_entry(f'Song {i+1}'))
        q.set_shuffle(ShuffleMode.ON)
        assert q.is_shuffled is True

    def test_set_shuffle_off(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(make_entry(f'Song {i+1}'))
        q.set_shuffle(ShuffleMode.ON)
        q.set_shuffle(ShuffleMode.OFF)
        assert q.is_shuffled is False


class TestMediaQueueRemove:

    def test_remove_by_position(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.add(make_entry('Song 3'))
        removed = q.remove(2)
        assert removed.display_title == 'Song 2'
        assert q.size == 2

    def test_remove_first(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.start_from_beginning()
        removed = q.remove(1)
        assert removed.display_title == 'Song 1'
        assert q.size == 1

    def test_remove_by_id(self):
        q = MediaQueue(chat_id=123)
        entry = make_entry('Song 1')
        q.add(entry)
        removed = q.remove_by_id(entry.id)
        assert removed is not None
        assert removed.display_title == 'Song 1'
        assert q.is_empty is True

    def test_remove_by_id_not_found(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        result = q.remove_by_id('nonexistent')
        assert result is None

    def test_remove_invalid_position_raises(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        with pytest.raises(InvalidPositionError):
            q.remove(5)


class TestMediaQueueAddNext:

    def test_add_next_inserts_after_current(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        q.start_from_beginning()  # Position 0 (Song 1)
        pos = q.add_next(make_entry('Song 1.5'))
        assert pos == 2  # 1-indexed
        assert q.size == 3
        # The new song should be at index 1
        assert q._entries[1].display_title == 'Song 1.5'

    def test_add_next_when_not_playing(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        pos = q.add_next(make_entry('Song 2'))
        # When not playing, adds to end
        assert pos == 2


class TestMediaQueueListing:

    def test_get_tracks(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.add(make_entry('Song 2'))
        tracks = q.get_tracks()
        assert len(tracks) == 2

    def test_get_upcoming(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(make_entry(f'Song {i+1}'))
        q.start_from_beginning()  # Position 0
        upcoming = q.get_upcoming()
        assert len(upcoming) == 4
        assert upcoming[0].display_title == 'Song 2'

    def test_get_upcoming_with_limit(self):
        q = MediaQueue(chat_id=123)
        for i in range(10):
            q.add(make_entry(f'Song {i+1}'))
        q.start_from_beginning()
        upcoming = q.get_upcoming(limit=3)
        assert len(upcoming) == 3

    def test_get_history(self):
        q = MediaQueue(chat_id=123)
        for i in range(5):
            q.add(make_entry(f'Song {i+1}'))
        q.start_from_beginning()
        q.get_next()  # Position 1
        q.get_next()  # Position 2
        history = q.get_history()
        assert len(history) == 2
        assert history[0].display_title == 'Song 1'

    def test_get_history_empty(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.start_from_beginning()
        history = q.get_history()
        assert len(history) == 0


class TestMediaQueueSerialization:

    def test_to_dict(self):
        q = MediaQueue(chat_id=123)
        q.add(make_entry('Song 1'))
        q.start_from_beginning()
        d = q.to_dict()
        assert d['chat_id'] == 123
        assert d['size'] == 1
        assert d['current_track'] is not None
        assert d['loop_mode'] == 'none'
        assert d['shuffle'] == 'off'
        assert 'volume' in d
