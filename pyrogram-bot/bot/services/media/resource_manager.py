"""
resource_manager.py

Tracks and cleans up all media player resources.

This is the central defense against memory leaks:
- Tracks all active players by chat_id
- Enforces a max concurrent stream limit
- Provides a cleanup_all() method for shutdown
- Periodically reaps dead players
- WeakRef-free design (we want strong refs for controlled cleanup)

SOLID:
- Single Responsibility: only tracks and disposes resources
"""

import asyncio
import weakref
from typing import Optional

from bot.core.logger import logger
from bot.services.media.exceptions import ResourceLimitExceededError
from bot.services.media.media_types import DEFAULT_LIMITS, MediaLimits
from bot.services.media.player.player_interface import IMediaPlayer


class ResourceManager:
    """
    Manages the lifecycle of all media player instances.

    Features:
    - Tracks active players per chat
    - Enforces concurrency limits
    - Auto-cleans finished players
    - Ensures all resources are disposed on shutdown
    """

    def __init__(self, limits: Optional[MediaLimits] = None) -> None:
        self._limits = limits or DEFAULT_LIMITS
        self._players: dict[int, IMediaPlayer] = {}  # chat_id -> player
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task[None]] = None
        self._stopped = False

    @property
    def active_count(self) -> int:
        """Number of active players."""
        return len(self._players)

    @property
    def max_allowed(self) -> int:
        return self._limits.max_concurrent_streams

    async def register(self, chat_id: int, player: IMediaPlayer) -> None:
        """
        Register a new player for a chat.

        Raises:
            ResourceLimitExceededError: if too many concurrent streams
            ValueError: if a player is already registered for this chat
        """
        async with self._lock:
            if self._stopped:
                raise RuntimeError('ResourceManager is stopped')

            if len(self._players) >= self._limits.max_concurrent_streams:
                raise ResourceLimitExceededError(
                    current=len(self._players),
                    max_allowed=self._limits.max_concurrent_streams,
                )

            if chat_id in self._players:
                # Dispose the old player before replacing
                old = self._players[chat_id]
                try:
                    await old.dispose()
                except Exception as e:
                    logger.warning(
                        'Error disposing old player',
                        chat_id=chat_id,
                        error=str(e),
                    )

            self._players[chat_id] = player
            logger.info(
                'Player registered',
                chat_id=chat_id,
                active=len(self._players),
            )

    async def get(self, chat_id: int) -> Optional[IMediaPlayer]:
        """Get the player for a chat (or None)."""
        async with self._lock:
            return self._players.get(chat_id)

    async def unregister(self, chat_id: int) -> None:
        """
        Unregister and dispose the player for a chat.

        Safe to call even if no player is registered.
        """
        async with self._lock:
            player = self._players.pop(chat_id, None)

        if player is not None:
            try:
                await player.dispose()
                logger.info('Player disposed', chat_id=chat_id)
            except Exception as e:
                logger.warning(
                    'Error disposing player',
                    chat_id=chat_id,
                    error=str(e),
                )

    async def dispose_player(self, chat_id: int) -> None:
        """Dispose the player for a chat (without removing from tracking)."""
        async with self._lock:
            player = self._players.get(chat_id)

        if player is not None:
            try:
                await player.dispose()
            except Exception as e:
                logger.warning(
                    'Error disposing player',
                    chat_id=chat_id,
                    error=str(e),
                )

    async def cleanup_finished(self) -> int:
        """
        Remove players that have finished playing.

        Returns:
            Number of players cleaned up
        """
        async with self._lock:
            to_remove = []

            for chat_id, player in self._players.items():
                # A player is "finished" if it's not playing and not paused
                if not player.is_playing() and not player.is_paused():
                    to_remove.append(chat_id)

            for chat_id in to_remove:
                player = self._players.pop(chat_id, None)
                if player:
                    try:
                        await player.dispose()
                    except Exception as e:
                        logger.warning(
                            'Error disposing finished player',
                            chat_id=chat_id,
                            error=str(e),
                        )

            if to_remove:
                logger.info('Cleaned up finished players', count=len(to_remove))

            return len(to_remove)

    async def cleanup_all(self) -> None:
        """
        Dispose ALL players. Call on shutdown.

        This is the ultimate memory leak prevention:
        even if something goes wrong, this ensures all
        FFmpeg processes are terminated.
        """
        self._stopped = True

        # Stop the cleanup task
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None

        async with self._lock:
            players = dict(self._players)
            self._players.clear()

        logger.info('Disposing all players', count=len(players))

        # Dispose all players concurrently
        dispose_tasks = []
        for chat_id, player in players.items():
            dispose_tasks.append(self._safe_dispose(chat_id, player))

        if dispose_tasks:
            await asyncio.gather(*dispose_tasks, return_exceptions=True)

        logger.info('All players disposed')

    async def _safe_dispose(self, chat_id: int, player: IMediaPlayer) -> None:
        """Safely dispose a player, catching any errors."""
        try:
            await player.dispose()
        except Exception as e:
            logger.warning(
                'Error during cleanup',
                chat_id=chat_id,
                error=str(e),
            )

    async def start_periodic_cleanup(self, interval_seconds: float = 60.0) -> None:
        """
        Start a background task that periodically cleans up finished players.

        Args:
            interval_seconds: How often to run cleanup (default: 60s)
        """
        if self._cleanup_task is not None:
            return

        self._cleanup_task = asyncio.create_task(self._cleanup_loop(interval_seconds))
        logger.info('Periodic cleanup started', interval=interval_seconds)

    async def _cleanup_loop(self, interval: float) -> None:
        """Background cleanup loop."""
        while not self._stopped:
            try:
                await asyncio.sleep(interval)
                cleaned = await self.cleanup_finished()
                if cleaned > 0:
                    logger.info('Periodic cleanup completed', cleaned=cleaned)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error('Cleanup loop error', error=str(e))
                await asyncio.sleep(10.0)

    def get_stats(self) -> dict:
        """Get resource manager statistics."""
        return {
            'active_players': len(self._players),
            'max_allowed': self._limits.max_concurrent_streams,
            'chat_ids': list(self._players.keys()),
        }
