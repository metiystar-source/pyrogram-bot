"""
client_interface.py

Abstract interface for voice chat clients.

This abstraction decouples the VoiceChatManager from the specific
implementation (PyTgCalls, Mock, future libraries).

Why an interface?
- The Manager depends on the abstraction, not the implementation
- We can swap implementations (real vs. mock vs. future) without touching the Manager
- Easier to test (inject a mock)

SOLID:
- Dependency Inversion: high-level Manager depends on this abstraction
- Open/Closed: new implementations can be added without modifying Manager
"""

from abc import ABC, abstractmethod
from typing import Any, Optional

from pyrogram import Client


class IVoiceChatClient(ABC):
    """
    Abstract interface for a voice chat client.

    Implementations must provide async methods for:
    - Starting/stopping the client itself
    - Joining/leaving a voice chat in a specific Telegram chat
    - Checking if currently connected
    - Getting connection info
    """

    @abstractmethod
    async def start(self, pyrogram_client: Client) -> None:
        """
        Initialize and start the voice chat client.

        Args:
            pyrogram_client: The Pyrogram Client to bind to.

        Raises:
            VoiceChatClientNotInitializedError: if startup fails
        """
        ...

    @abstractmethod
    async def stop(self) -> None:
        """Gracefully stop the voice chat client."""
        ...

    @abstractmethod
    async def join(self, chat_id: int) -> bool:
        """
        Join the voice chat in the specified chat.

        Args:
            chat_id: Telegram chat ID where the voice chat is active

        Returns:
            True if joined successfully, False otherwise

        Raises:
            VoiceChatNotFoundError: if no active voice chat in the chat
            VoiceChatConnectionFailedError: if connection fails
        """
        ...

    @abstractmethod
    async def leave(self, chat_id: int) -> bool:
        """
        Leave the voice chat in the specified chat.

        Args:
            chat_id: Telegram chat ID

        Returns:
            True if left successfully, False if wasn't connected
        """
        ...

    @abstractmethod
    async def is_connected(self, chat_id: int) -> bool:
        """
        Check if connected to the voice chat in the specified chat.

        Args:
            chat_id: Telegram chat ID

        Returns:
            True if currently connected
        """
        ...

    @abstractmethod
    async def get_active_chats(self) -> dict[int, dict[str, Any]]:
        """
        Get all chats where the client is currently connected.

        Returns:
            Dict mapping chat_id -> connection info
        """
        ...

    @abstractmethod
    def is_started(self) -> bool:
        """
        Check if the client itself has been started.

        Returns:
            True if start() has been called successfully
        """
        ...
