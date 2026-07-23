"""
ffmpeg_player.py

FFmpeg-based implementation of IMediaPlayer.

Transcodes media to a raw audio stream suitable for voice chat:
- Format: raw PCM or Opus
- Sample rate: 48 kHz (Telegram voice chat requirement)
- Channels: 2 (stereo) or 1 (mono)
- Bitrate: configurable via quality preset

The player streams output in chunks to avoid buffering the entire
file in memory (memory leak prevention).

SOLID:
- Dependency Inversion: implements IMediaPlayer
- Single Responsibility: only runs FFmpeg and produces bytes
"""

import asyncio
import time
from typing import AsyncIterator, Optional

from bot.core.logger import logger
from bot.services.media.exceptions import FFmpegProcessError
from bot.services.media.media_source import MediaInfo
from bot.services.media.media_types import MediaQuality, get_quality_preset
from bot.services.media.player.ffmpeg_process import FFmpegProcess
from bot.services.media.player.player_interface import IMediaPlayer


# Telegram voice chat audio requirements:
# - Sample rate: 48000 Hz
# - Channels: 1 (mono) for voice, 2 (stereo) for music
# - Format: raw s16le PCM or Opus
VOICE_CHAT_SAMPLE_RATE = 48000
VOICE_CHAT_CHANNELS = 2  # Stereo for music
VOICE_CHAT_AUDIO_FORMAT = 's16le'  # Raw signed 16-bit little-endian


class FFmpegPlayer(IMediaPlayer):
    """
    Media player backed by FFmpeg.

    Transcodes the input media to raw PCM audio at 48kHz stereo,
    suitable for streaming to a Telegram voice chat.

    Memory leak prevention:
    - Output is read in chunks (not buffered entirely)
    - FFmpegProcess limits stderr buffer size
    - dispose() guarantees process termination
    - No internal caching of audio data
    """

    def __init__(self) -> None:
        self._process: Optional[FFmpegProcess] = None
        self._media_info: Optional[MediaInfo] = None
        self._quality: Optional[MediaQuality] = None
        self._paused = False
        self._started_at: Optional[float] = None
        self._paused_at: Optional[float] = None
        self._total_paused_time: float = 0.0
        self._disposed = False

    async def start(self, media_info: MediaInfo, quality: MediaQuality) -> None:
        """Start transcoding and streaming the media."""
        if self._process is not None:
            raise RuntimeError('FFmpegPlayer already started — call stop() first')

        self._media_info = media_info
        self._quality = quality
        self._paused = False
        self._total_paused_time = 0.0

        # Build FFmpeg arguments
        args = self._build_ffmpeg_args(media_info, quality)

        logger.info(
            'Starting FFmpeg player',
            media=media_info.source.display_name,
            duration=media_info.duration_formatted,
            quality=quality.value,
        )

        # Create and start the FFmpeg process
        self._process = FFmpegProcess(
            args=args,
            stdout_pipe=True,
            stderr_capture=True,
        )
        await self._process.start()

        self._started_at = time.monotonic()
        logger.info('FFmpeg player started', pid=self._process.return_code)

    def _build_ffmpeg_args(self, info: MediaInfo, quality: MediaQuality) -> list[str]:
        """
        Build the FFmpeg command-line arguments.

        Output format: raw s16le PCM at 48kHz stereo
        """
        preset = get_quality_preset(quality)

        args: list[str] = []

        # Input options
        args.extend([
            '-re',  # Read input at native frame rate (prevents fast reading)
            '-i', info.source.path,
        ])

        # Audio encoding (always present for voice chat)
        args.extend([
            '-vn',  # No video output (audio only)
            '-acodec', 'pcm_s16le',  # Raw PCM 16-bit
            '-ar', str(VOICE_CHAT_SAMPLE_RATE),  # 48 kHz
            '-ac', str(VOICE_CHAT_CHANNELS),  # Stereo
            '-b:a', preset.audio_bitrate,  # Bitrate
            '-f', VOICE_CHAT_AUDIO_FORMAT,  # Raw format
            '-flush_packets', '1',  # Flush immediately (low latency)
            'pipe:1',  # Output to stdout
        ])

        return args

    async def stop(self) -> None:
        """Stop playback and terminate the FFmpeg process."""
        if self._process is None:
            return

        logger.info('Stopping FFmpeg player')
        await self._process.terminate()

        # Check exit code
        if self._process.return_code and self._process.return_code < 0:
            logger.warning(
                'FFmpeg was killed by signal',
                signal=-self._process.return_code,
            )

        self._process = None
        self._paused = False

    async def pause(self) -> None:
        """Pause playback by suspending the FFmpeg process (SIGSTOP)."""
        if self._process is None or self._paused:
            return

        # Send SIGSTOP to pause the process
        import signal
        try:
            self._process._process.send_signal(signal.SIGSTOP)  # type: ignore
            self._paused = True
            self._paused_at = time.monotonic()
            logger.info('FFmpeg player paused')
        except Exception as e:
            logger.error('Failed to pause FFmpeg', error=str(e))

    async def resume(self) -> None:
        """Resume playback by continuing the FFmpeg process (SIGCONT)."""
        if self._process is None or not self._paused:
            return

        import signal
        try:
            self._process._process.send_signal(signal.SIGCONT)  # type: ignore
            self._paused = False

            # Track paused time for position calculation
            if self._paused_at:
                self._total_paused_time += time.monotonic() - self._paused_at
                self._paused_at = None

            logger.info('FFmpeg player resumed')
        except Exception as e:
            logger.error('Failed to resume FFmpeg', error=str(e))

    async def read_chunk(self, chunk_size: int = 4096) -> AsyncIterator[bytes]:
        """
        Yield chunks of audio data from FFmpeg stdout.

        The consumer should call this in a loop and send each chunk
        to the voice chat.
        """
        if self._process is None:
            return

        async for chunk in self._process.read_stdout(chunk_size):
            yield chunk

        # Process exited — check for errors
        code = self._process.return_code
        if code is not None and code != 0:
            stderr = self._process.stderr_output
            raise FFmpegProcessError(
                f'FFmpeg exited with code {code}: {stderr[:500]}',
                return_code=code,
            )

    def is_playing(self) -> bool:
        """Check if actively playing (not paused, process running)."""
        if self._process is None:
            return False
        return self._process.is_running and not self._paused

    def is_paused(self) -> bool:
        """Check if playback is paused."""
        return self._paused

    async def get_position_seconds(self) -> float:
        """
        Get the current playback position.

        Calculated from wall clock time minus paused time.
        This is an approximation — for precise seeking, we'd need
        to parse FFmpeg's progress output.
        """
        if self._started_at is None:
            return 0.0

        now = time.monotonic()
        elapsed = now - self._started_at - self._total_paused_time

        if self._paused and self._paused_at:
            elapsed -= (now - self._paused_at)

        return max(0.0, elapsed)

    async def dispose(self) -> None:
        """
        Dispose of all resources.

        Idempotent — safe to call multiple times.
        """
        if self._disposed:
            return

        self._disposed = True

        if self._process is not None:
            await self._process.terminate()
            self._process = None

        self._media_info = None
        self._quality = None
        self._paused = False

        logger.debug('FFmpegPlayer disposed')

    async def __aenter__(self) -> 'FFmpegPlayer':
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.dispose()
