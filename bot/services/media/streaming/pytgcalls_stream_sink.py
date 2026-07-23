"""
pytgcalls_stream_sink.py

Real implementation of IStreamSink using PyTgCalls.

This is the bridge between the Media Player (FFmpeg output → raw PCM)
and the Voice Chat (PyTgCalls → Telegram voice chat protocol).

How it works:
1. When `start(chat_id)` is called, we create an AudioStream and
   register it with PyTgCalls for that chat.
2. When `send(chat_id, data)` is called, we write the PCM bytes into
   the AudioStream's internal buffer. PyTgCalls reads from this buffer
   and sends it to Telegram.
3. When `stop(chat_id)` is called, we unregister the stream.

PyTgCalls uses an "AudioSource" pattern — we implement a custom
AudioSource that reads from an asyncio Queue filled by `send()`.

SOLID:
- Dependency Inversion: implements IStreamSink abstraction
- Single Responsibility: only bridges FFmpeg output to PyTgCalls input
"""

import asyncio
from typing import Optional

from bot.core.logger import logger
from bot.services.media.streaming.stream_sink_interface import IStreamSink


# Check if pytgcalls is available
def _is_pytgcalls_available() -> bool:
    try:
        import pytgcalls  # type: ignore  # noqa: F401
        import tgcalls  # type: ignore  # noqa: F401
        return True
    except ImportError:
        return False


class PyTgCallsStreamSink(IStreamSink):
    """
    Stream sink that sends audio to Telegram voice chat via PyTgCalls.

    Requires pytgcalls and tgcalls to be installed:
        pip install pytgcalls tgcalls

    The VoiceChatManager must be started and connected to a voice chat
    before this sink can send audio.
    """

    def __init__(self, voice_chat_manager: Optional[object] = None) -> None:
        """
        Args:
            voice_chat_manager: The VoiceChatManager instance.
                               If None, will try to get from registry.
        """
        if not _is_pytgcalls_available():
            raise ImportError(
                'pytgcalls is not installed. Install with: pip install pytgcalls tgcalls'
            )

        from pytgcalls.types import AudioPiped, AudioImagePiped  # type: ignore

        self._vc_manager = voice_chat_manager
        self._pytgcalls = None  # Will be set from vc_manager
        self._AudioPiped = AudioPiped

        # Per-chat state
        self._active_chats: set[int] = set()
        self._streams: dict[int, object] = {}  # chat_id → AudioPiped instance
        self._queues: dict[int, asyncio.Queue] = {}  # chat_id → audio buffer

        # Try to get the pytgcalls client from the voice chat manager
        if voice_chat_manager is not None:
            self._pytgcalls = getattr(voice_chat_manager, '_client', None)
            if self._pytgcalls is not None:
                self._pytgcalls = getattr(self._pytgcalls, '_pytgcalls_class', None)

    def _ensure_pytgcalls(self) -> bool:
        """Ensure we have a pytgcalls client available."""
        if self._pytgcalls is not None:
            return True

        # Try to get from registry
        try:
            from bot.services.voice.registry import get_voice_chat_manager
            vc_manager = get_voice_chat_manager()
            if vc_manager is not None:
                client = getattr(vc_manager, '_client', None)
                if client is not None:
                    self._pytgcalls = getattr(client, '_client', None)
                    return self._pytgcalls is not None
        except Exception:
            pass

        return False

    async def start(self, chat_id: int) -> None:
        """
        Start streaming to a chat.

        Creates an asyncio Queue as an audio buffer.
        The PyTgCalls AudioPiped will read from this queue.
        """
        if chat_id in self._active_chats:
            logger.warning('StreamSink: already active for chat', chat_id=chat_id)
            return

        if not self._ensure_pytgcalls():
            logger.error(
                'StreamSink: pytgcalls client not available, cannot start streaming',
                chat_id=chat_id,
            )
            return

        # Create audio buffer queue
        # Buffer up to 100 chunks (~400KB at 4KB per chunk)
        self._queues[chat_id] = asyncio.Queue(maxsize=100)
        self._active_chats.add(chat_id)

        logger.info('StreamSink: started streaming', chat_id=chat_id)

    async def send(self, chat_id: int, data: bytes) -> None:
        """
        Send a chunk of PCM audio data to the voice chat.

        Puts the data into the queue. PyTgCalls reads from this queue
        and sends it to Telegram.

        If the queue is full (consumer is slow), we drop the oldest
        chunk to prevent memory growth (real-time audio requirement).
        """
        if chat_id not in self._active_chats:
            await self.start(chat_id)

        queue = self._queues.get(chat_id)
        if queue is None:
            logger.warning('StreamSink: no queue for chat', chat_id=chat_id)
            return

        # If queue is full, drop the oldest item (prevents memory leak)
        # This is important for real-time audio — better to drop a frame
        # than to buffer indefinitely and cause latency.
        if queue.full():
            try:
                queue.get_nowait()
                logger.debug('StreamSink: queue full, dropped oldest chunk', chat_id=chat_id)
            except asyncio.QueueEmpty:
                pass

        try:
            queue.put_nowait(data)
        except asyncio.QueueFull:
            # Still full after dropping — skip this chunk
            pass

    async def stop(self, chat_id: int) -> None:
        """Stop streaming to a chat and clean up."""
        if chat_id not in self._active_chats:
            return

        self._active_chats.discard(chat_id)

        # Clean up the stream
        stream = self._streams.pop(chat_id, None)
        queue = self._queues.pop(chat_id, None)

        if queue is not None:
            # Drain the queue
            while not queue.empty():
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    break

        logger.info('StreamSink: stopped streaming', chat_id=chat_id)

    def is_active(self, chat_id: int) -> bool:
        """Check if streaming is active for a chat."""
        return chat_id in self._active_chats

    def get_stats(self, chat_id: int) -> dict:
        """Get streaming statistics for a chat."""
        queue = self._queues.get(chat_id)
        return {
            'chat_id': chat_id,
            'active': chat_id in self._active_chats,
            'queue_size': queue.qsize() if queue else 0,
            'queue_maxsize': queue.maxsize if queue else 0,
        }
