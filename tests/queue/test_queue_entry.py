"""
test_queue_entry.py

Tests for QueueEntry data model.
"""

import pytest
from bot.services.queue.queue_entry import QueueEntry
from bot.services.media.media_types import MediaType


class TestQueueEntry:

    def test_from_path_file(self):
        entry = QueueEntry.from_path('/path/to/song.mp3', title='My Song', user_id=123)
        assert entry.source.path == '/path/to/song.mp3'
        assert entry.title == 'My Song'
        assert entry.added_by_user_id == 123
        assert len(entry.id) == 12

    def test_from_path_url(self):
        entry = QueueEntry.from_path('https://example.com/song.mp3')
        assert entry.source.is_url is True

    def test_display_title_with_custom_title(self):
        entry = QueueEntry.from_path('/path/to/song.mp3', title='Custom Title')
        assert entry.display_title == 'Custom Title'

    def test_display_title_without_custom_title(self):
        entry = QueueEntry.from_path('/path/to/song.mp3')
        assert entry.display_title == 'song.mp3'

    def test_duration_formatted_short(self):
        entry = QueueEntry.from_path('/path/to/song.mp3')
        entry.duration_seconds = 90  # 1:30
        assert entry.duration_formatted == '01:30'

    def test_duration_formatted_long(self):
        entry = QueueEntry.from_path('/path/to/song.mp3')
        entry.duration_seconds = 3661  # 1:01:01
        assert entry.duration_formatted == '01:01:01'

    def test_duration_formatted_unknown(self):
        entry = QueueEntry.from_path('/path/to/song.mp3')
        assert entry.duration_formatted == '??:??'

    def test_type_icon_audio(self):
        entry = QueueEntry.from_path('/path/to/song.mp3')
        entry.media_type = MediaType.AUDIO
        assert entry.type_icon == '🎵'

    def test_type_icon_video(self):
        entry = QueueEntry.from_path('/path/to/video.mp4')
        entry.media_type = MediaType.VIDEO
        assert entry.type_icon == '🎬'

    def test_to_dict(self):
        entry = QueueEntry.from_path('/path/to/song.mp3', title='Test', user_id=123)
        entry.duration_seconds = 180
        entry.media_type = MediaType.AUDIO
        d = entry.to_dict()
        assert d['title'] == 'Test'
        assert d['duration'] == '03:00'
        assert d['type'] == 'audio'
        assert d['added_by'] == 123

    def test_equality_by_id(self):
        entry1 = QueueEntry.from_path('/path/to/song.mp3')
        entry2 = QueueEntry.from_path('/path/to/song.mp3')
        assert entry1 != entry2  # Different IDs

    def test_hash_by_id(self):
        entry = QueueEntry.from_path('/path/to/song.mp3')
        assert hash(entry) == hash(entry.id)

    def test_unique_ids(self):
        entry1 = QueueEntry.from_path('/path/to/song.mp3')
        entry2 = QueueEntry.from_path('/path/to/song.mp3')
        assert entry1.id != entry2.id
