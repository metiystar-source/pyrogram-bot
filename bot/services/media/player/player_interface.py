"""
player_interface.py

Abstract interface for media players.

Decouples the MediaPlayerManager from the specific implementation
(FFmpeg, future libraries, mock for testing).

SOLID:
- Dependency Inversion: Manager depends on abstraction, not implementation
- Open/Closed: new player implementations can be added
"""

from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from bot.services.media.media_source import MediaInfo
from bot.services.media.media_types import MediaQuality


class IMediaPlayer(ABC):
    """
    Abstract interface for a media player.

    A "player" is responsible for:
    - Starting an FFmpeg (or other) process to transcode media
    - Producing a byte stream of audio/video data
    - Supporting pause/resume/stop operations
    - Cleaning up resources when done

    The player does NOT know about Telegram or voice chats.
    It just produces bytes.
    """

    @abstractmethod
    async def start(self, media_info: MediaInfo, quality: MediaQuality) -> None:
        """
        Start playing the media.

        Args:
            media_info: Validated media info (from MediaValidator)
            quality: Desired quality preset

        Raises:
            FFmpegProcessError: if the process fails to start
        """
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Stop playback and terminate the process."""
        ...

    @abstractmethod
    async def pause(self) -> None:
        """Pause playback (suspend the process)."""
        ...

    @abstractmethod
    async def resume(self) -> None:
        """Resume playback (continue the process)."""
        ...

    @abstractmethod
    def read_chunk(self, chunk_size: int = 4096) -> AsyncIterator[bytes]:
        """
        Async generator that yields media data chunks.

        Args:
            chunk_size: Bytes per chunk

        Yields:
            Bytes chunks of media data
        """
        ...

    @abstractmethod
    def is_playing(self) -> bool:
        """Check if the player is actively playing."""
        ...

    @abstractmethod
    def is_paused(self) -> bool:
        """Check if playback is paused."""
        ...

    @abstractmethod
    async def get_position_seconds(self) -> float:
        """Get the current playback position in seconds."""
        ...

    @abstractmethod
    async def dispose(self) -> None:
        """
        Dispose of all resources (process, buffers).

        Must be called when the player is no longer needed.
        Idempotent — safe to call multiple times.
        """
        ...
