"""
test_media_failures.py

Tests for media player failure scenarios.

Tests:
- FFmpeg not available
- Media file not found
- Unsupported format
- File too large/long
- Resource limit exceeded
- Process termination
- Memory leak prevention
"""

import asyncio
import os
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.services.media.exceptions import (
    MediaNotFoundError,
    MediaNotSupportedError,
    MediaTooLargeError,
    MediaTooLongError,
    FFmpegNotAvailableError,
    FFmpegProcessError,
    MediaPlayerNotInitializedError,
    MediaPlayerAlreadyPlayingError,
    MediaPlayerNotPlayingError,
    InvalidSeekPositionError,
    ResourceLimitExceededError,
)
from bot.services.media.media_source import MediaSource, MediaInfo
from bot.services.media.media_types import (
    MediaType,
    MediaQuality,
    MediaLimits,
    DEFAULT_LIMITS,
    get_media_type,
)
from bot.services.media.media_validator import MediaValidator
from bot.services.media.player.mock_player import MockPlayer
from bot.services.media.player.ffmpeg_process import FFmpegProcess
from bot.services.media.resource_manager import ResourceManager


FIXTURES_DIR = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
TEST_MP3 = os.path.join(FIXTURES_DIR, 'test_tone.mp3')


class TestMediaNotFound:

    @pytest.mark.asyncio
    async def test_nonexistent_file_raises(self):
        validator = MediaValidator()
        source = MediaSource.from_file('/nonexistent/file.mp3')
        with pytest.raises(MediaNotFoundError):
            await validator.validate(source)

    def test_media_not_found_error_message(self):
        error = MediaNotFoundError('/path/to/missing.mp3')
        assert '/path/to/missing.mp3' in str(error)


class TestUnsupportedFormat:

    def test_unsupported_format_error(self):
        error = MediaNotSupportedError('xyz')
        assert 'xyz' in str(error)

    def test_unsupported_format_detected(self):
        source = MediaSource.from_file('/path/to/file.xyz')
        assert source.is_supported is False

    def test_supported_audio_formats(self):
        for fmt in ['mp3', 'wav', 'ogg', 'm4a', 'flac', 'opus']:
            assert get_media_type(fmt) == MediaType.AUDIO

    def test_supported_video_formats(self):
        for fmt in ['mp4', 'mkv', 'webm', 'avi', 'mov']:
            assert get_media_type(fmt) == MediaType.VIDEO

    def test_unknown_format(self):
        assert get_media_type('xyz') == MediaType.UNKNOWN


class TestMediaTooLarge:

    def test_too_large_error(self):
        error = MediaTooLargeError(size_mb=150, max_mb=100)
        assert '150' in str(error)
        assert '100' in str(error)

    def test_default_max_size(self):
        assert DEFAULT_LIMITS.max_file_size_mb == 100.0


class TestMediaTooLong:

    def test_too_long_error(self):
        error = MediaTooLongError(duration_min=90, max_min=60)
        assert '90' in str(error)
        assert '60' in str(error)

    def test_default_max_duration(self):
        assert DEFAULT_LIMITS.max_duration_minutes == 60.0


class TestFFmpegFailures:

    @pytest.mark.asyncio
    async def test_ffmpeg_not_available_error(self):
        error = FFmpegNotAvailableError()
        assert 'FFmpeg' in str(error)

    @pytest.mark.asyncio
    async def test_ffmpeg_process_error(self):
        error = FFmpegProcessError(reason='timeout', return_code=124)
        assert 'timeout' in str(error)
        assert error.return_code == 124

    @pytest.mark.asyncio
    async def test_ffmpeg_process_terminates_on_error(self):
        """FFmpeg process should be terminated even on error."""
        # Create a process with invalid args (will fail)
        args = ['-invalid_flag']
        proc = FFmpegProcess(args=args)

        try:
            await proc.start()
            # Wait for it to exit
            await proc.wait()
        except Exception:
            pass
        finally:
            await proc.terminate()

        # Process should be terminated
        assert proc.is_running is False

    @pytest.mark.asyncio
    async def test_ffmpeg_process_double_terminate_safe(self):
        """Terminating twice should not raise."""
        args = ['-version']
        proc = FFmpegProcess(args=args)
        await proc.start()
        await proc.terminate()
        await proc.terminate()  # Should not raise
        assert proc.is_running is False


class TestMediaPlayerFailures:

    @pytest.mark.asyncio
    async def test_not_initialized_error(self):
        error = MediaPlayerNotInitializedError()
        assert len(str(error)) > 0

    @pytest.mark.asyncio
    async def test_already_playing_error(self):
        error = MediaPlayerAlreadyPlayingError(chat_id=123)
        assert '123' in str(error)

    @pytest.mark.asyncio
    async def test_not_playing_error(self):
        error = MediaPlayerNotPlayingError(chat_id=456)
        assert '456' in str(error)

    @pytest.mark.asyncio
    async def test_invalid_seek_position_error(self):
        error = InvalidSeekPositionError(position=999, duration=180)
        assert '999' in str(error)
        assert '180' in str(error)

    @pytest.mark.asyncio
    async def test_resource_limit_exceeded_error(self):
        error = ResourceLimitExceededError(current=6, max_allowed=5)
        assert '6' in str(error)
        assert '5' in str(error)

    @pytest.mark.asyncio
    async def test_mock_player_simulated_failure(self):
        """MockPlayer with simulate_failure should raise on read."""
        player = MockPlayer(simulate_failure=True)
        from bot.services.media.media_source import MediaInfo, MediaSource
        from bot.services.media.media_types import MediaType, MediaQuality

        info = MediaInfo(
            source=MediaSource.from_file('test.mp3', title='Test'),
            duration_seconds=2.0,
            size_bytes=1000,
            media_type=MediaType.AUDIO,
        )

        await player.start(info, MediaQuality.MEDIUM)

        with pytest.raises(RuntimeError, match='Simulated'):
            async for _ in player.read_chunk():
                pass

        await player.dispose()


class TestResourceManagerFailures:

    @pytest.mark.asyncio
    async def test_resource_limit_enforced(self):
        rm = ResourceManager(limits=MediaLimits(max_concurrent_streams=2))

        await rm.register(1, MockPlayer())
        await rm.register(2, MockPlayer())

        with pytest.raises(ResourceLimitExceededError):
            await rm.register(3, MockPlayer())

    @pytest.mark.asyncio
    async def test_register_after_shutdown_raises(self):
        rm = ResourceManager()
        await rm.cleanup_all()

        with pytest.raises(RuntimeError, match='stopped'):
            await rm.register(1, MockPlayer())

    @pytest.mark.asyncio
    async def test_unregister_nonexistent_is_safe(self):
        rm = ResourceManager()
        # Should not raise
        await rm.unregister(999)

    @pytest.mark.asyncio
    async def test_cleanup_all_disposes_everything(self):
        rm = ResourceManager()
        p1 = MockPlayer()
        p2 = MockPlayer()

        await rm.register(1, p1)
        await rm.register(2, p2)

        await rm.cleanup_all()

        assert rm.active_count == 0

    @pytest.mark.asyncio
    async def test_cleanup_finished_removes_idle(self):
        rm = ResourceManager()

        # A finished player (not playing, not paused)
        finished = MockPlayer()
        await rm.register(1, finished)

        # An active player
        from bot.services.media.media_source import MediaInfo, MediaSource
        from bot.services.media.media_types import MediaType, MediaQuality
        active = MockPlayer()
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


class TestMediaSourceEdgeCases:

    def test_url_with_query_string(self):
        source = MediaSource.from_url('https://example.com/song.mp3?token=abc&user=123')
        assert source.extension == 'mp3'

    def test_url_no_extension(self):
        source = MediaSource.from_url('https://example.com/path/')
        assert source.extension == ''

    def test_file_no_extension(self):
        source = MediaSource.from_file('/path/to/file')
        assert source.extension == ''

    def test_uppercase_extension(self):
        source = MediaSource.from_file('/path/to/SONG.MP3')
        assert source.extension == 'mp3'
        assert source.media_type == MediaType.AUDIO

    def test_url_display_name(self):
        source = MediaSource.from_url('https://example.com/path/to/song.mp3')
        assert source.display_name == 'song.mp3'

    def test_custom_title_overrides_display_name(self):
        source = MediaSource.from_file('/path/to/song.mp3', title='My Custom Title')
        assert source.display_name == 'My Custom Title'

    def test_from_string_detects_url(self):
        source = MediaSource.from_string('https://example.com/song.mp3')
        assert source.is_url is True

    def test_from_string_detects_file(self):
        source = MediaSource.from_string('/path/to/song.mp3')
        assert source.is_url is False


class TestMediaInfoFormatting:

    def _make_info(self, **kwargs):
        defaults = {
            'source': MediaSource.from_file('test.mp3', title='Test Song'),
            'duration_seconds': 180,
            'size_bytes': 5_000_000,
            'media_type': MediaType.AUDIO,
        }
        defaults.update(kwargs)
        return MediaInfo(**defaults)

    def test_duration_short(self):
        info = self._make_info(duration_seconds=90)
        assert info.duration_formatted == '01:30'

    def test_duration_long(self):
        info = self._make_info(duration_seconds=3661)
        assert info.duration_formatted == '01:01:01'

    def test_duration_zero(self):
        info = self._make_info(duration_seconds=0)
        assert info.duration_formatted == '00:00'

    def test_size_mb(self):
        info = self._make_info(size_bytes=5_242_880)  # 5 MB
        assert abs(info.size_mb - 5.0) < 0.1

    def test_resolution_labels(self):
        for height, expected in [(360, '360p'), (480, '480p'), (720, '720p'),
                                  (1080, '1080p'), (2160, '4K')]:
            info = self._make_info(
                media_type=MediaType.VIDEO,
                video_height=height,
            )
            assert info.resolution_label == expected

    def test_audio_only_no_resolution(self):
        info = self._make_info()
        assert info.resolution_label is None
        assert info.is_audio_only is True
