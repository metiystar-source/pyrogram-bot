"""
stream_sink_interface.py

Abstract interface for streaming audio data to a voice chat.

The StreamSink is the bridge between the Media Player (which produces
raw PCM audio bytes via FFmpeg) and the Voice Chat client (which sends
those bytes to Telegram's voice chat protocol).

This abstraction allows:
- PyTgCallsStreamSink: real implementation using pytgcalls
- MockStreamSink: for testing without a real voice chat
- Future implementations (e.g., different voice chat libraries)

SOLID:
- Dependency Inversion: MediaPlayerManager depends on this abstraction
- Open/Closed: new implementations can be added without modifying the manager
"""

from abc import ABC, abstractmethod
from typing import Optional


class IStreamSink(ABC):
    """
    Abstract interface for sending audio data to a voice chat.

    The Media Player calls `send()` repeatedly with chunks of raw
    PCM audio data (s16le, 48kHz, stereo). The implementation is
    responsible for forwarding these bytes to the voice chat.

    Lifecycle:
        1. start(chat_id) — called when playback begins for a chat
        2. send(chat_id, data) — called for each audio chunk
        3. stop(chat_id) — called when playback stops for a chat
    """

    @abstractmethod
    async def start(self, chat_id: int) -> None:
        """
        Prepare to stream audio to the given chat.

        Called once before the first `send()` for a chat.
        Implementations should set up any necessary state
        (e.g., create a stream object in pytgcalls).
        """
        ...

    @abstractmethod
    async def send(self, chat_id: int, data: bytes) -> None:
        """
        Send a chunk of audio data to the voice chat.

        Args:
            chat_id: The Telegram chat ID
            data: Raw PCM audio bytes (s16le, 48kHz, stereo)

        This is called repeatedly by the Media Player's stream loop.
        Implementations should be fast and non-blocking.
        """
        ...

    @abstractmethod
    async def stop(self, chat_id: int) -> None:
        """
        Stop streaming audio to the given chat.

        Called when playback stops (either naturally or via stop()).
        Implementations should clean up any resources.
        """
        ...

    @abstractmethod
    def is_active(self, chat_id: int) -> bool:
        """
        Check if streaming is active for a chat.

        Returns:
            True if the sink is currently streaming to this chat
        """
        ...
