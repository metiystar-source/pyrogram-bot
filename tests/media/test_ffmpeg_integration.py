"""
test_ffmpeg_integration.py

Integration tests that use real FFmpeg with a generated test audio file.

These tests verify:
- FFmpeg is available
- ffprobe can parse media metadata
- FFmpeg can transcode audio to raw PCM
- The FFmpegProcess wrapper handles cleanup correctly

Skipped if FFmpeg is not installed.
"""

import asyncio
import os
import pytest

from bot.services.media.player.ffmpeg_process import (
    FFmpegProcess,
    check_ffmpeg_available,
    ensure_ffmpeg_available,
)


# Skip all tests in this module if FFmpeg is not available
pytestmark = pytest.mark.skipif(
    not asyncio.get_event_loop().run_until_complete(check_ffmpeg_available()),
    reason='FFmpeg not available',
)

# Path to test fixtures
FIXTURES_DIR = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
TEST_MP3 = os.path.join(FIXTURES_DIR, 'test_tone.mp3')
TEST_WAV = os.path.join(FIXTURES_DIR, 'test_stereo.wav')


class TestFFmpegAvailability:

    @pytest.mark.asyncio
    async def test_check_ffmpeg_available(self):
        assert await check_ffmpeg_available() is True

    @pytest.mark.asyncio
    async def test_ensure_ffmpeg_available(self):
        # Should not raise
        await ensure_ffmpeg_available()


class TestFFmpegProcess:

    @pytest.mark.asyncio
    async def test_process_start_and_terminate(self):
        """Test that a process can be started and cleanly terminated."""
        args = [
            '-i', TEST_MP3,
            '-f', 's16le',
            '-ac', '1',
            '-ar', '48000',
            'pipe:1',
        ]

        proc = FFmpegProcess(args=args)
        await proc.start()

        assert proc.is_running is True

        await proc.terminate()
        assert proc.is_running is False

    @pytest.mark.asyncio
    async def test_process_async_context_manager(self):
        """Test the async context manager interface."""
        args = ['-i', TEST_MP3, '-f', 's16le', '-ac', '1', '-ar', '48000', 'pipe:1']

        async with FFmpegProcess(args=args) as proc:
            assert proc.is_running is True
            # Read a few bytes
            data = await proc._process.stdout.read(1024)  # type: ignore
            assert len(data) > 0

        # After context exit, process should be terminated
        assert proc.is_running is False

    @pytest.mark.asyncio
    async def test_read_stdout_yields_data(self):
        """Test that read_stdout yields audio data chunks."""
        args = ['-i', TEST_MP3, '-f', 's16le', '-ac', '1', '-ar', '48000', 'pipe:1']

        proc = FFmpegProcess(args=args)
        await proc.start()

        chunks = []
        async for chunk in proc.read_stdout(chunk_size=1024):
            chunks.append(chunk)
            if len(chunks) >= 5:
                break  # Don't read everything

        await proc.terminate()

        assert len(chunks) > 0
        assert all(isinstance(c, bytes) for c in chunks)
        assert all(len(c) > 0 for c in chunks)

    @pytest.mark.asyncio
    async def test_stderr_is_captured(self):
        """Test that stderr output is captured (with size limit)."""
        # Use an invalid input to trigger an error
        args = ['-i', '/nonexistent/file.mp3', '-f', 's16le', 'pipe:1']

        proc = FFmpegProcess(args=args)
        await proc.start()

        # Wait for the process to exit (it should fail)
        await proc.wait()

        # Should have captured some stderr
        stderr = proc.stderr_output
        assert len(stderr) > 0
        assert 'No such file' in stderr or 'cannot' in stderr.lower()

    @pytest.mark.asyncio
    async def test_stderr_buffer_is_limited(self):
        """Test that stderr buffer doesn't grow unbounded."""
        # Generate a lot of stderr by using verbose logging
        args = ['-v', 'debug', '-i', TEST_MP3, '-f', 's16le', '-ac', '1', '-ar', '48000', 'pipe:1']

        proc = FFmpegProcess(args=args)
        await proc.start()

        # Read all of stdout to let the process finish
        async for _ in proc.read_stdout():
            pass

        await proc.wait()

        # stderr buffer should be at most 16KB
        from bot.services.media.player.ffmpeg_process import MAX_STDERR_BUFFER_BYTES
        assert len(proc._stderr_buffer) <= MAX_STDERR_BUFFER_BYTES + 4096  # small overshoot ok


class TestMediaValidator:

    @pytest.mark.asyncio
    async def test_validate_mp3_file(self):
        from bot.services.media.media_source import MediaSource
        from bot.services.media.media_validator import MediaValidator

        validator = MediaValidator()
        source = MediaSource.from_file(TEST_MP3)

        info = await validator.validate(source)

        assert info.duration_seconds > 0
        assert info.size_bytes > 0
        assert info.media_type.value == 'audio'
        assert info.audio_codec is not None

    @pytest.mark.asyncio
    async def test_validate_wav_file(self):
        from bot.services.media.media_source import MediaSource
        from bot.services.media.media_validator import MediaValidator

        validator = MediaValidator()
        source = MediaSource.from_file(TEST_WAV)

        info = await validator.validate(source)

        assert info.duration_seconds > 0
        assert info.size_bytes > 0
        assert info.media_type.value == 'audio'

    @pytest.mark.asyncio
    async def test_validate_nonexistent_file_raises(self):
        from bot.services.media.exceptions import MediaNotFoundError
        from bot.services.media.media_source import MediaSource
        from bot.services.media.media_validator import MediaValidator

        validator = MediaValidator()
        source = MediaSource.from_file('/nonexistent/song.mp3')

        with pytest.raises(MediaNotFoundError):
            await validator.validate(source)


class TestFFmpegPlayer:

    @pytest.mark.asyncio
    async def test_player_start_and_read(self):
        """Test that FFmpegPlayer can start and produce audio data."""
        from bot.services.media.media_source import MediaInfo, MediaSource
        from bot.services.media.media_types import MediaType, MediaQuality
        from bot.services.media.player.ffmpeg_player import FFmpegPlayer

        source = MediaSource.from_file(TEST_MP3)
        info = MediaInfo(
            source=source,
            duration_seconds=2.0,
            size_bytes=os.path.getsize(TEST_MP3),
            media_type=MediaType.AUDIO,
            audio_codec='mp3',
        )

        player = FFmpegPlayer()
        await player.start(info, MediaQuality.MEDIUM)

        assert player.is_playing() is True

        # Read some data
        chunks = []
        async for chunk in player.read_chunk(chunk_size=1024):
            chunks.append(chunk)
            if len(chunks) >= 3:
                break

        await player.stop()

        assert len(chunks) > 0
        assert all(isinstance(c, bytes) for c in chunks)

    @pytest.mark.asyncio
    async def test_player_dispose_cleans_up(self):
        """Test that dispose terminates the process."""
        from bot.services.media.media_source import MediaInfo, MediaSource
        from bot.services.media.media_types import MediaType, MediaQuality
        from bot.services.media.player.ffmpeg_player import FFmpegPlayer

        source = MediaSource.from_file(TEST_MP3)
        info = MediaInfo(
            source=source,
            duration_seconds=2.0,
            size_bytes=os.path.getsize(TEST_MP3),
            media_type=MediaType.AUDIO,
        )

        player = FFmpegPlayer()
        await player.start(info, MediaQuality.MEDIUM)

        assert player.is_playing() is True

        await player.dispose()

        assert player.is_playing() is False

    @pytest.mark.asyncio
    async def test_player_dispose_is_idempotent(self):
        """Test that dispose can be called multiple times."""
        from bot.services.media.media_source import MediaInfo, MediaSource
        from bot.services.media.media_types import MediaType, MediaQuality
        from bot.services.media.player.ffmpeg_player import FFmpegPlayer

        source = MediaSource.from_file(TEST_MP3)
        info = MediaInfo(
            source=source,
            duration_seconds=2.0,
            size_bytes=os.path.getsize(TEST_MP3),
            media_type=MediaType.AUDIO,
        )

        player = FFmpegPlayer()
        await player.start(info, MediaQuality.MEDIUM)

        await player.dispose()
        await player.dispose()  # Should not raise
