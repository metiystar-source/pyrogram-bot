"""
mock_stream_sink.py

Mock implementation of IStreamSink for development and testing.

Simply counts the bytes received and logs chunk sizes.
No actual audio is sent anywhere.

SOLID:
- Liskov Substitution: can replace any IStreamSink
- Single Responsibility: only simulates streaming
"""

from typing import Optional

from bot.core.logger import logger
from bot.services.media.streaming.stream_sink_interface import IStreamSink


class MockStreamSink(IStreamSink):
    """
    Mock stream sink that discards audio data.

    Used when:
    - pytgcalls is not installed
    - Running tests
    - Development without a real voice chat

    Tracks statistics for verification in tests.
    """

    def __init__(self) -> None:
        self._active_chats: set[int] = set()
        self._bytes_sent: dict[int, int] = {}
        self._chunks_sent: dict[int, int] = {}

    async def start(self, chat_id: int) -> None:
        """Start streaming (mock: just track the chat)."""
        self._active_chats.add(chat_id)
        self._bytes_sent[chat_id] = 0
        self._chunks_sent[chat_id] = 0
        logger.info('MockStreamSink: started streaming', chat_id=chat_id)

    async def send(self, chat_id: int, data: bytes) -> None:
        """Send audio data (mock: just count bytes)."""
        if chat_id not in self._active_chats:
            # Auto-start if not started
            await self.start(chat_id)

        self._bytes_sent[chat_id] = self._bytes_sent.get(chat_id, 0) + len(data)
        self._chunks_sent[chat_id] = self._chunks_sent.get(chat_id, 0) + 1

        logger.debug(
            'MockStreamSink: audio chunk',
            chat_id=chat_id,
            bytes=len(data),
            total_bytes=self._bytes_sent[chat_id],
            total_chunks=self._chunks_sent[chat_id],
        )

    async def stop(self, chat_id: int) -> None:
        """Stop streaming (mock: remove from active)."""
        self._active_chats.discard(chat_id)
        logger.info(
            'MockStreamSink: stopped streaming',
            chat_id=chat_id,
            total_bytes=self._bytes_sent.get(chat_id, 0),
            total_chunks=self._chunks_sent.get(chat_id, 0),
        )

    def is_active(self, chat_id: int) -> bool:
        """Check if streaming is active."""
        return chat_id in self._active_chats

    def get_stats(self, chat_id: int) -> dict:
        """Get streaming statistics for a chat."""
        return {
            'chat_id': chat_id,
            'active': chat_id in self._active_chats,
            'total_bytes': self._bytes_sent.get(chat_id, 0),
            'total_chunks': self._chunks_sent.get(chat_id, 0),
        }

    def get_all_stats(self) -> dict[int, dict]:
        """Get statistics for all chats."""
        return {
            chat_id: self.get_stats(chat_id)
            for chat_id in self._bytes_sent
        }

    def reset(self) -> None:
        """Reset all statistics."""
        self._active_chats.clear()
        self._bytes_sent.clear()
        self._chunks_sent.clear()
