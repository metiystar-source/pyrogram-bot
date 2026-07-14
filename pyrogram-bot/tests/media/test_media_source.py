"""
test_media_source.py

Tests for MediaSource and MediaInfo classes.
"""

import pytest
from bot.services.media.media_source import MediaSource, MediaInfo
from bot.services.media.media_types import MediaType


class TestMediaSource:

    def test_from_file(self):
        source = MediaSource.from_file('/path/to/song.mp3')
        assert source.path == '/path/to/song.mp3'
        assert source.is_url is False

    def test_from_url(self):
        source = MediaSource.from_url('https://example.com/song.mp3')
        assert source.path == 'https://example.com/song.mp3'
        assert source.is_url is True

    def test_from_string_file(self):
        source = MediaSource.from_string('/path/to/song.mp3')
        assert source.is_url is False

    def test_from_string_url(self):
        source = MediaSource.from_string('https://example.com/song.mp3')
        assert source.is_url is True

    def test_extension_file(self):
        source = MediaSource.from_file('/path/to/song.mp3')
        assert source.extension == 'mp3'

    def test_extension_url_with_query(self):
        source = MediaSource.from_url('https://example.com/song.mp3?token=abc')
        assert source.extension == 'mp3'

    def test_extension_no_extension(self):
        source = MediaSource.from_file('/path/to/song')
        assert source.extension == ''

    def test_media_type_audio(self):
        source = MediaSource.from_file('/path/to/song.mp3')
        assert source.media_type == MediaType.AUDIO

    def test_media_type_video(self):
        source = MediaSource.from_file('/path/to/video.mp4')
        assert source.media_type == MediaType.VIDEO

    def test_media_type_unknown(self):
        source = MediaSource.from_file('/path/to/file.xyz')
        assert source.media_type == MediaType.UNKNOWN

    def test_is_supported_true(self):
        source = MediaSource.from_file('/path/to/song.mp3')
        assert source.is_supported is True

    def test_is_supported_false(self):
        source = MediaSource.from_file('/path/to/file.xyz')
        assert source.is_supported is False

    def test_display_name_file(self):
        source = MediaSource.from_file('/path/to/song.mp3')
        assert source.display_name == 'song.mp3'

    def test_display_name_url(self):
        source = MediaSource.from_url('https://example.com/path/song.mp3')
        assert source.display_name == 'song.mp3'

    def test_display_name_custom_title(self):
        source = MediaSource.from_file('/path/to/song.mp3', title='My Song')
        assert source.display_name == 'My Song'

    def test_display_name_url_with_query(self):
        source = MediaSource.from_url('https://example.com/path/song.mp3?token=abc')
        assert source.display_name == 'song.mp3'


class TestMediaInfo:

    def _make_info(self, **kwargs) -> MediaInfo:
        defaults = {
            'source': MediaSource.from_file('test.mp3', title='Test Song'),
            'duration_seconds': 180.0,
            'size_bytes': 5_000_000,
            'media_type': MediaType.AUDIO,
        }
        defaults.update(kwargs)
        return MediaInfo(**defaults)

    def test_duration_formatted_mmss(self):
        info = self._make_info(duration_seconds=180)  # 3:00
        assert info.duration_formatted == '03:00'

    def test_duration_formatted_hhmmss(self):
        info = self._make_info(duration_seconds=3661)  # 1:01:01
        assert info.duration_formatted == '01:01:01'

    def test_size_mb(self):
        info = self._make_info(size_bytes=5_000_000)
        assert abs(info.size_mb - 4.77) < 0.1

    def test_resolution_label_720p(self):
        info = self._make_info(
            media_type=MediaType.VIDEO,
            video_height=720,
        )
        assert info.resolution_label == '720p'

    def test_resolution_label_1080p(self):
        info = self._make_info(
            media_type=MediaType.VIDEO,
            video_height=1080,
        )
        assert info.resolution_label == '1080p'

    def test_resolution_label_4k(self):
        info = self._make_info(
            media_type=MediaType.VIDEO,
            video_height=2160,
        )
        assert info.resolution_label == '4K'

    def test_resolution_label_none_for_audio(self):
        info = self._make_info()
        assert info.resolution_label is None

    def test_is_audio_only_true(self):
        info = self._make_info()
        assert info.is_audio_only is True

    def test_is_audio_only_false(self):
        info = self._make_info(
            media_type=MediaType.VIDEO,
            video_codec='h264',
        )
        assert info.is_audio_only is False

    def test_to_dict(self):
        info = self._make_info()
        d = info.to_dict()
        assert d['title'] == 'Test Song'
        assert d['duration_formatted'] == '03:00'
        assert d['media_type'] == 'audio'
