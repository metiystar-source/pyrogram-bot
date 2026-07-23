"""
mock_player.py

Mock implementation of IMediaPlayer for testing.

Produces fake audio data without running FFmpeg.
Useful for unit tests that don't need a real media file.

SOLID:
- Liskov Substitution: can replace any IMediaPlayer
"""

import asyncio
import time
from typing import AsyncIterator, Optional

from bot.services.media.media_source import MediaInfo
from bot.services.media.media_types import MediaQuality
from bot.services.media.player.player_interface import IMediaPlayer


# Generate a fake 1-second audio chunk (s16le, 48kHz, stereo)
# 48000 samples/sec * 2 bytes/sample * 2 channels = 192000 bytes/sec
CHUNK_SIZE = 4096


class MockPlayer(IMediaPlayer):
    """Mock player that generates fake audio data."""

    def __init__(self, simulate_failure: bool = False) -> None:
        self._started = False
        self._paused = False
        self._media_info: Optional[MediaInfo] = None
        self._quality: Optional[MediaQuality] = None
        self._started_at: Optional[float] = None
        self._total_paused_time: float = 0.0
        self._paused_at: Optional[float] = None
        self._simulate_failure = simulate_failure
        self._chunks_produced = 0
        self._disposed = False

    async def start(self, media_info: MediaInfo, quality: MediaQuality) -> None:
        self._media_info = media_info
        self._quality = quality
        self._started = True
        self._started_at = time.monotonic()
        self._chunks_produced = 0

    async def stop(self) -> None:
        self._started = False
        self._paused = False

    async def pause(self) -> None:
        if not self._started or self._paused:
            return
        self._paused = True
        self._paused_at = time.monotonic()

    async def resume(self) -> None:
        if not self._paused:
            return
        self._paused = False
        if self._paused_at:
            self._total_paused_time += time.monotonic() - self._paused_at
            self._paused_at = None

    async def read_chunk(self, chunk_size: int = CHUNK_SIZE) -> AsyncIterator[bytes]:
        """Generate fake audio chunks for the duration of the media."""
        if not self._started or not self._media_info:
            return

        duration = self._media_info.duration_seconds
        # Calculate how many chunks we need
        bytes_per_second = 48000 * 2 * 2  # 48kHz * 2 bytes * 2 channels
        total_bytes = int(duration * bytes_per_second)
        chunks_needed = (total_bytes // chunk_size) + 1

        for i in range(chunks_needed):
            if self._simulate_failure and i == 3:
                raise RuntimeError('Simulated player failure')

            # Yield fake data (zeros = silence)
            actual_size = min(chunk_size, total_bytes - (i * chunk_size))
            if actual_size <= 0:
                break

            self._chunks_produced += 1
            yield bytes(actual_size)

            # Small delay to simulate real-time playback
            await asyncio.sleep(0.001)

    def is_playing(self) -> bool:
        return self._started and not self._paused and not self._disposed

    def is_paused(self) -> bool:
        return self._paused

    async def get_position_seconds(self) -> float:
        if self._started_at is None:
            return 0.0

        now = time.monotonic()
        elapsed = now - self._started_at - self._total_paused_time

        if self._paused and self._paused_at:
            elapsed -= (now - self._paused_at)

        return max(0.0, elapsed)

    async def dispose(self) -> None:
        if self._disposed:
            return
        self._disposed = True
        self._started = False
        self._paused = False

    async def __aenter__(self) -> 'MockPlayer':
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.dispose()

    @property
    def chunks_produced(self) -> int:
        """Number of chunks produced (for testing)."""
        return self._chunks_produced
