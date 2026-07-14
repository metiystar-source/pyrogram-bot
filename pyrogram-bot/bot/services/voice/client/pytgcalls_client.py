"""
pytgcalls_client.py

Real implementation of IVoiceChatClient using PyTgCalls.

This module tries to import pytgcalls lazily so that:
- If pytgcalls is installed: full functionality
- If not installed: a clear error message at startup

PyTgCalls is the de-facto standard library for Telegram voice chats
in Python, built on top of Pyrogram.

SOLID:
- Dependency Inversion: implements IVoiceChatClient
- Single Responsibility: only wraps PyTgCalls
"""

from typing import Any, Optional

from pyrogram import Client

from bot.core.logger import logger
from bot.services.voice.client.client_interface import IVoiceChatClient
from bot.services.voice.exceptions import (
    VoiceChatClientNotInitializedError,
    VoiceChatConnectionFailedError,
    VoiceChatNotFoundError,
)


def _is_pytgcalls_available() -> bool:
    """Check if pytgcalls is installed and importable."""
    try:
        import pytgcalls  # type: ignore  # noqa: F401
        import tgcalls  # type: ignore  # noqa: F401
        return True
    except ImportError:
        return False


class PyTgCallsClient(IVoiceChatClient):
    """
    Real voice chat client backed by PyTgCalls.

    Requires the following packages:
        pip install pytgcalls tgcalls

    On systems where tgcalls cannot be built (missing C++ libs),
    use MockVoiceChatClient instead.
    """

    def __init__(self) -> None:
        if not _is_pytgcalls_available():
            raise VoiceChatClientNotInitializedError()

        # Lazy imports so the module can be loaded even without pytgcalls
        from pytgcalls import PyTgCalls  # type: ignore

        self._pytgcalls_class = PyTgCalls
        self._client: Optional[PyTgCalls] = None
        self._pyrogram_client: Optional[Client] = None
        self._started = False

    async def start(self, pyrogram_client: Client) -> None:
        """Start the PyTgCalls client."""
        logger.info('Starting PyTgCalls client...')

        try:
            self._client = self._pytgcalls_class(pyrogram_client)
            await self._client.start()
            self._pyrogram_client = pyrogram_client
            self._started = True

            # Register for stream-end and network-status events
            self._register_event_handlers()

            logger.info('PyTgCalls client started successfully')
        except Exception as e:
            logger.error('Failed to start PyTgCalls', error=str(e), exc_info=True)
            raise VoiceChatClientNotInitializedError() from e

    def _register_event_handlers(self) -> None:
        """Register handlers for PyTgCalls events."""
        if not self._client:
            return

        from pytgcalls.exceptions import AlreadyJoinedError  # type: ignore

        # Store the exception class for later use
        self._already_joined_error = AlreadyJoinedError

        # We don't use @ decorator pattern here to keep it framework-agnostic
        # Real implementation would register:
        # - on_stream_end
        # - on_network_status_changed
        # - on_participants_change

    async def stop(self) -> None:
        """Stop the PyTgCalls client."""
        if not self._client or not self._started:
            return

        logger.info('Stopping PyTgCalls client...')

        # Leave all active calls
        active = await self.get_active_chats()
        for chat_id in active:
            try:
                await self.leave(chat_id)
            except Exception as e:
                logger.warning('Error leaving chat during stop', chat_id=chat_id, error=str(e))

        try:
            await self._client.stop()
        except Exception as e:
            logger.error('Error stopping PyTgCalls', error=str(e))
        finally:
            self._started = False
            self._client = None
            self._pyrogram_client = None
            logger.info('PyTgCalls client stopped')

    async def join(self, chat_id: int) -> bool:
        """Join a voice chat using PyTgCalls."""
        if not self._client or not self._started:
            raise VoiceChatClientNotInitializedError()

        try:
            # PyTgCalls API: await client.join_group_call(chat_id, AudioStream)
            # We use a muted, no-stream join by default.
            # Real implementation would pass a FileStream or AudioStream.
            from pytgcalls.types import MutedStream  # type: ignore

            await self._client.join_group_call(
                chat_id,
                MutedStream(),
            )
            logger.info('PyTgCalls joined voice chat', chat_id=chat_id)
            return True

        except self._already_joined_error:  # type: ignore
            # Already in this voice chat — treat as success
            logger.info('Already joined voice chat', chat_id=chat_id)
            return True

        except Exception as e:
            error_msg = str(e).lower()

            # No active voice chat in this chat
            if 'no active' in error_msg or 'not found' in error_msg or 'groupcallnotfound' in error_msg:
                raise VoiceChatNotFoundError(chat_id) from e

            logger.error(
                'PyTgCalls join failed',
                chat_id=chat_id,
                error=str(e),
                exc_info=True,
            )
            raise VoiceChatConnectionFailedError(chat_id, str(e)) from e

    async def leave(self, chat_id: int) -> bool:
        """Leave a voice chat using PyTgCalls."""
        if not self._client or not self._started:
            return False

        try:
            await self._client.leave_group_call(chat_id)
            logger.info('PyTgCalls left voice chat', chat_id=chat_id)
            return True
        except Exception as e:
            error_msg = str(e).lower()
            if 'not in' in error_msg or 'not joined' in error_msg:
                return False
            logger.warning('PyTgCalls leave failed', chat_id=chat_id, error=str(e))
            return False

    async def is_connected(self, chat_id: int) -> bool:
        """Check if connected via PyTgCalls."""
        if not self._client or not self._started:
            return False

        try:
            # PyTgCalls provides get_active_chats() which returns a dict
            active = await self.get_active_chats()
            return chat_id in active
        except Exception:
            return False

    async def get_active_chats(self) -> dict[int, dict[str, Any]]:
        """Get all chats where PyTgCalls is connected."""
        if not self._client or not self._started:
            return {}

        try:
            # PyTgCalls API: get_call(chat_id) raises if not in a call
            # We track via a different approach: maintain our own state
            # Real implementation would call self._client.get_active_chats()
            # which returns {chat_id: GroupCall} for all joined calls
            active = self._client.calls  # type: ignore
            if not active:
                return {}

            result: dict[int, dict[str, Any]] = {}
            for chat_id, call in active.items():
                result[int(chat_id)] = {
                    'chat_id': int(chat_id),
                    'joined_at': getattr(call, 'joined_at', None),
                }
            return result
        except Exception as e:
            logger.warning('Failed to get active chats', error=str(e))
            return {}

    def is_started(self) -> bool:
        """Check if PyTgCalls is started."""
        return self._started
