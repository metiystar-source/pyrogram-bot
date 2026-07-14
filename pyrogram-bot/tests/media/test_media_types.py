"""
test_media_types.py

Tests for media type definitions, format detection, and quality presets.
"""

import pytest
from bot.services.media.media_types import (
    MediaType,
    MediaQuality,
    SUPPORTED_AUDIO_FORMATS,
    SUPPORTED_VIDEO_FORMATS,
    SUPPORTED_FORMATS,
    QUALITY_PRESETS,
    DEFAULT_LIMITS,
    get_media_type,
    is_format_supported,
    get_quality_preset,
)


class TestMediaType:

    def test_audio_type(self):
        assert MediaType.AUDIO.value == 'audio'

    def test_video_type(self):
        assert MediaType.VIDEO.value == 'video'

    def test_unknown_type(self):
        assert MediaType.UNKNOWN.value == 'unknown'


class TestFormatDetection:

    def test_mp3_is_audio(self):
        assert get_media_type('mp3') == MediaType.AUDIO

    def test_wav_is_audio(self):
        assert get_media_type('wav') == MediaType.AUDIO

    def test_ogg_is_audio(self):
        assert get_media_type('ogg') == MediaType.AUDIO

    def test_mp4_is_video(self):
        assert get_media_type('mp4') == MediaType.VIDEO

    def test_mkv_is_video(self):
        assert get_media_type('mkv') == MediaType.VIDEO

    def test_webm_is_video(self):
        assert get_media_type('webm') == MediaType.VIDEO

    def test_unknown_format(self):
        assert get_media_type('xyz') == MediaType.UNKNOWN

    def test_format_with_dot(self):
        assert get_media_type('.mp3') == MediaType.AUDIO

    def test_format_uppercase(self):
        assert get_media_type('MP3') == MediaType.AUDIO

    def test_is_format_supported_true(self):
        assert is_format_supported('mp3') is True
        assert is_format_supported('mp4') is True

    def test_is_format_supported_false(self):
        assert is_format_supported('xyz') is False

    def test_supported_formats_are_frozen(self):
        """SUPPORTED_FORMATS should be immutable."""
        with pytest.raises(AttributeError):
            SUPPORTED_FORMATS.add('xyz')  # type: ignore

    def test_audio_video_union(self):
        assert SUPPORTED_FORMATS == SUPPORTED_AUDIO_FORMATS | SUPPORTED_VIDEO_FORMATS


class TestQualityPresets:

    def test_all_qualities_have_presets(self):
        for quality in MediaQuality:
            assert quality in QUALITY_PRESETS

    def test_low_quality_preset(self):
        preset = get_quality_preset(MediaQuality.LOW)
        assert preset.audio_bitrate == '64k'
        assert preset.video_resolution == '640:360'

    def test_medium_quality_preset(self):
        preset = get_quality_preset(MediaQuality.MEDIUM)
        assert preset.audio_bitrate == '128k'
        assert preset.video_resolution == '854:480'

    def test_high_quality_preset(self):
        preset = get_quality_preset(MediaQuality.HIGH)
        assert preset.audio_bitrate == '192k'
        assert preset.video_resolution == '1280:720'

    def test_original_quality_preset(self):
        preset = get_quality_preset(MediaQuality.ORIGINAL)
        assert preset.video_resolution is None

    def test_get_preset_fallback(self):
        """Invalid quality should fall back to medium."""
        preset = get_quality_preset(None)  # type: ignore
        assert preset.audio_bitrate == '128k'


class TestMediaLimits:

    def test_default_limits(self):
        assert DEFAULT_LIMITS.max_file_size_mb == 100.0
        assert DEFAULT_LIMITS.max_duration_minutes == 60.0
        assert DEFAULT_LIMITS.max_concurrent_streams == 5
