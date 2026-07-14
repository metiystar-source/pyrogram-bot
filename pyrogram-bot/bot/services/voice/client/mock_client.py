"""
mock_client.py

Mock implementation of IVoiceChatClient.

Used when:
- pytgcalls is not installed (development without binary deps)
- Running tests (no real Telegram connection needed)
- Development without an actual voice chat

The mock simulates:
- Join/leave success/failure
- Connection state tracking
- Random disconnections (for testing reconnection logic)

SOLID:
- Liskov Substitution: can replace any IVoiceChatClient implementation
- Single Responsibility: only simulates voice chat behavior
"""

import asyncio
import random
from typing import Any, Optional

from pyrogram import Client

from bot.core.logger import logger
from bot.services.voice.client.client_interface import IVoiceChatClient
from bot.services.voice.exceptions import (
    VoiceChatConnectionFailedError,
    VoiceChatNotFoundError,
)


class MockVoiceChatClient(IVoiceChatClient):
    """In-memory mock voice chat client for development and testing."""

    def __init__(
        self,
        simulate_failures: bool = False,
        failure_rate: float = 0.2,
    ) -> None:
        """
        Args:
            simulate_failures: If True, randomly fail join/leave operations
            failure_rate: Probability of failure (0.0 to 1.0)
        """
        self._started = False
        self._pyrogram_client: Optional[Client] = None
        self._connected_chats: dict[int, dict[str, Any]] = {}
        self._simulate_failures = simulate_failures
        self._failure_rate = failure_rate
        # Simulated active voice chats (chats that "have" a voice chat running)
        self._active_vcs: set[int] = set()

    async def start(self, pyrogram_client: Client) -> None:
        """Start the mock client."""
        logger.info('Starting MockVoiceChatClient...')
        self._pyrogram_client = pyrogram_client
        self._started = True
        # Simulate startup delay
        await asyncio.sleep(0.1)
        logger.info('MockVoiceChatClient started')

    async def stop(self) -> None:
        """Stop the mock client and leave all chats."""
        logger.info('Stopping MockVoiceChatClient...')
        for chat_id in list(self._connected_chats.keys()):
            await self.leave(chat_id)
        self._started = False
        self._pyrogram_client = None
        logger.info('MockVoiceChatClient stopped')

    async def join(self, chat_id: int) -> bool:
        """Simulate joining a voice chat."""
        if not self._started:
            raise VoiceChatConnectionFailedError(chat_id, 'client not started')

        # Simulate network delay
        await asyncio.sleep(0.2)

        # Check if there's an active voice chat in this chat
        if chat_id not in self._active_vcs:
            raise VoiceChatNotFoundError(chat_id)

        # Simulate random failure
        if self._simulate_failures and random.random() < self._failure_rate:
            raise VoiceChatConnectionFailedError(chat_id, 'simulated failure')

        # Already connected?
        if chat_id in self._connected_chats:
            return True

        # Join
        self._connected_chats[chat_id] = {
            'joined_at': asyncio.get_event_loop().time(),
            'chat_id': chat_id,
        }
        logger.info('MockVoiceChatClient joined chat', chat_id=chat_id)
        return True

    async def leave(self, chat_id: int) -> bool:
        """Simulate leaving a voice chat."""
        if not self._started:
            return False

        # Simulate network delay
        await asyncio.sleep(0.1)

        if chat_id not in self._connected_chats:
            return False

        del self._connected_chats[chat_id]
        logger.info('MockVoiceChatClient left chat', chat_id=chat_id)
        return True

    async def is_connected(self, chat_id: int) -> bool:
        """Check if connected to a chat."""
        return chat_id in self._connected_chats

    async def get_active_chats(self) -> dict[int, dict[str, Any]]:
        """Get all connected chats."""
        return dict(self._connected_chats)

    def is_started(self) -> bool:
        """Check if the client is started."""
        return self._started

    # ========================================
    # Test helpers (not in the interface)
    # ========================================

    def set_active_vc(self, chat_id: int, active: bool = True) -> None:
        """
        Simulate the existence (or not) of a voice chat in a chat.

        Call this before join() to set up the test scenario.
        """
        if active:
            self._active_vcs.add(chat_id)
        else:
            self._active_vcs.discard(chat_id)

    def force_disconnect(self, chat_id: int) -> None:
        """
        Force a disconnection (simulates network drop).

        Used to test reconnection logic.
        """
        if chat_id in self._connected_chats:
            del self._connected_chats[chat_id]
            logger.warning('MockVoiceChatClient force-disconnected', chat_id=chat_id)

    def get_connected_chat_count(self) -> int:
        """Get the number of currently connected chats."""
        return len(self._connected_chats)
