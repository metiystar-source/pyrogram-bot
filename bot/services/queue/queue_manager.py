"""
queue_manager.py

QueueManager — orchestrates per-chat queues and playback.

Responsibilities:
- Create/get/dispose MediaQueue per chat
- Coordinate with MediaPlayerManager for actual playback
- Handle play/pause/resume/skip/stop operations
- Apply loop/shuffle/volume settings
- Emit events for observers (track started, skipped, queue empty, etc.)
- Auto-advance to next track when current finishes

This is the ONLY class that handlers should interact with for queue operations.

SOLID:
- Single Responsibility: orchestrates queue + playback
- Dependency Inversion: depends on MediaPlayerManager abstraction
"""

import asyncio
from typing import Any, Awaitable, Callable, Optional

from bot.core.logger import logger
from bot.services.media.exceptions import MediaPlayerNotInitializedError
from bot.services.media.media_types import MediaQuality
from bot.services.media.media_source import MediaSource
from bot.services.media.manager import MediaPlayerManager
from bot.services.queue.exceptions import (
    QueueEmptyError,
    QueueNotInitializedError,
    QueueNotPlayingError,
)
from bot.services.queue.media_queue import MediaQueue
from bot.services.queue.queue_entry import QueueEntry
from bot.services.queue.types import (
    DEFAULT_MAX_QUEUE_SIZE,
    DEFAULT_VOLUME,
    LoopMode,
    QueueState,
    ShuffleMode,
)


# Event handler type
QueueEventHandler = Callable[[dict[str, Any]], Awaitable[None]]


class QueueManager:
    """
    Manages media queues for all chats and coordinates playback.

    Usage:
        qm = QueueManager(media_player_manager=mp_manager)
        await qm.start()
        await qm.add_track(chat_id, '/path/to/song.mp3', user_id=123)
        await qm.play(chat_id)
        ...
        await qm.shutdown()
    """

    def __init__(
        self,
        media_player_manager: Optional[MediaPlayerManager] = None,
        max_queue_size: int = DEFAULT_MAX_QUEUE_SIZE,
        default_quality: MediaQuality = MediaQuality.MEDIUM,
    ) -> None:
        self._media_player = media_player_manager
        self._max_queue_size = max_queue_size
        self._default_quality = default_quality

        # Per-chat queues
        self._queues: dict[int, MediaQueue] = {}

        # Per-chat locks (prevent concurrent ops on same chat)
        self._locks: dict[int, asyncio.Lock] = {}

        # Event handlers
        self._event_handlers: list[QueueEventHandler] = []

        self._started = False
        self._shutdown = False

    # ========================================
    # Lifecycle
    # ========================================

    async def start(self) -> None:
        """Start the queue manager."""
        if self._started:
            return

        logger.info('Starting QueueManager...')

        # Subscribe to media player events for auto-advance
        if self._media_player:
            self._media_player.on_event(self._on_media_player_event)

        self._started = True
        logger.info('QueueManager started')

    async def shutdown(self) -> None:
        """Stop all queues and clean up."""
        if not self._started:
            return

        logger.info('Shutting down QueueManager...')
        self._shutdown = True

        # Stop all playback
        for chat_id in list(self._queues.keys()):
            try:
                await self.stop(chat_id)
            except Exception as e:
                logger.warning('Error stopping queue during shutdown', chat_id=chat_id, error=str(e))

        self._queues.clear()
        self._locks.clear()
        self._started = False
        logger.info('QueueManager shut down')

    # ========================================
    # Queue access
    # ========================================

    def get_queue(self, chat_id: int) -> MediaQueue:
        """Get the queue for a chat (creating it if needed)."""
        if chat_id not in self._queues:
            self._queues[chat_id] = MediaQueue(
                chat_id=chat_id,
                max_size=self._max_queue_size,
            )
        return self._queues[chat_id]

    def has_queue(self, chat_id: int) -> bool:
        """Check if a queue exists for a chat."""
        return chat_id in self._queues

    # ========================================
    # Add / Remove tracks
    # ========================================

    async def add_track(
        self,
        chat_id: int,
        source: str,
        title: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> int:
        """
        Add a track to the queue.

        Args:
            chat_id: Telegram chat ID
            source: File path or URL
            title: Optional display title
            user_id: Who added it

        Returns:
            Position in the queue (1-indexed)
        """
        self._ensure_started()

        queue = self.get_queue(chat_id)
        entry = QueueEntry.from_path(source, title=title, user_id=user_id)
        position = queue.add(entry)

        await self._emit_event('track_added', chat_id, {
            'track': entry.to_dict(),
            'position': position,
            'queue_size': queue.size,
        })

        logger.info(
            'Track added to queue',
            chat_id=chat_id,
            title=entry.display_title,
            position=position,
            queue_size=queue.size,
        )

        return position

    async def add_next(
        self,
        chat_id: int,
        source: str,
        title: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> int:
        """Add a track right after the current one."""
        self._ensure_started()

        queue = self.get_queue(chat_id)
        entry = QueueEntry.from_path(source, title=title, user_id=user_id)
        position = queue.add_next(entry)

        await self._emit_event('track_added_next', chat_id, {
            'track': entry.to_dict(),
            'position': position,
            'queue_size': queue.size,
        })

        return position

    async def remove_track(self, chat_id: int, position: int) -> Optional[QueueEntry]:
        """Remove a track by its 1-indexed position."""
        self._ensure_started()

        queue = self.get_queue(chat_id)
        entry = queue.remove(position)

        await self._emit_event('track_removed', chat_id, {
            'track': entry.to_dict(),
            'position': position,
            'queue_size': queue.size,
        })

        return entry

    async def clear_queue(self, chat_id: int) -> int:
        """Clear all tracks from the queue."""
        self._ensure_started()

        queue = self.get_queue(chat_id)
        count = queue.clear()

        await self._emit_event('queue_cleared', chat_id, {'removed_count': count})

        return count

    # ========================================
    # Playback control
    # ========================================

    async def play(self, chat_id: int) -> None:
        """
        Start playing the queue from the current position.

        If the queue is empty, raises QueueEmptyError.
        If already playing, is a no-op.
        """
        self._ensure_started()
        self._ensure_media_player()

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)

            if queue.is_empty:
                raise QueueEmptyError(chat_id)

            if queue.state == QueueState.PLAYING:
                return  # Already playing

            # If paused, just resume
            if queue.state == QueueState.PAUSED:
                await self._resume_playback(chat_id)
                return

            # Get the track to play
            current = queue.get_current()
            if current is None:
                current = queue.start_from_beginning()

            if current is None:
                raise QueueEmptyError(chat_id)

            await self._play_entry(chat_id, current)

    async def pause(self, chat_id: int) -> None:
        """Pause playback."""
        self._ensure_started()
        self._ensure_media_player()

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)

            if queue.state != QueueState.PLAYING:
                raise QueueNotPlayingError(chat_id)

            await self._media_player.pause(chat_id)  # type: ignore
            queue.set_state(QueueState.PAUSED)

            await self._emit_event('paused', chat_id, {
                'current_track': queue.get_current().to_dict() if queue.get_current() else None,
            })

    async def resume(self, chat_id: int) -> None:
        """Resume paused playback."""
        self._ensure_started()
        self._ensure_media_player()

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)

            if queue.state != QueueState.PAUSED:
                raise QueueNotPlayingError(chat_id)

            await self._resume_playback(chat_id)

    async def skip(self, chat_id: int) -> Optional[QueueEntry]:
        """
        Skip to the next track.

        Returns:
            The next track, or None if the queue is exhausted
        """
        self._ensure_started()
        self._ensure_media_player()

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)

            if queue.is_empty:
                raise QueueEmptyError(chat_id)

            # Stop current playback
            await self._media_player.stop(chat_id, reason='skip')  # type: ignore

            # Get next track
            next_entry = queue.get_next()

            if next_entry is None:
                # Queue exhausted
                queue.set_state(QueueState.IDLE)
                await self._emit_event('queue_finished', chat_id, {})
                return None

            queue.set_state(QueueState.PLAYING)
            await self._play_entry(chat_id, next_entry, is_skip=True)

            return next_entry

    async def previous(self, chat_id: int) -> Optional[QueueEntry]:
        """Go back to the previous track."""
        self._ensure_started()
        self._ensure_media_player()

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)

            if queue.is_empty:
                raise QueueEmptyError(chat_id)

            await self._media_player.stop(chat_id, reason='previous')  # type: ignore

            prev_entry = queue.get_previous()

            if prev_entry is None:
                return None

            queue.set_state(QueueState.PLAYING)
            await self._play_entry(chat_id, prev_entry)

            return prev_entry

    async def stop(self, chat_id: int) -> None:
        """Stop playback and reset position to beginning."""
        self._ensure_started()

        if self._media_player:
            await self._media_player.stop(chat_id, reason='queue stop')

        queue = self.get_queue(chat_id)
        queue.set_state(QueueState.IDLE)
        queue._current_position = -1  # Reset to before the first track

        await self._emit_event('stopped', chat_id, {})

    async def jump_to(self, chat_id: int, position: int) -> Optional[QueueEntry]:
        """Jump to a specific track by position (1-indexed)."""
        self._ensure_started()
        self._ensure_media_player()

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)
            entry = queue.jump_to(position)

            # Stop current and play the new one
            await self._media_player.stop(chat_id, reason='jump')  # type: ignore
            queue.set_state(QueueState.PLAYING)
            await self._play_entry(chat_id, entry, is_skip=True)

            return entry

    # ========================================
    # Loop / Shuffle / Volume
    # ========================================

    async def set_loop_mode(self, chat_id: int, mode: LoopMode) -> LoopMode:
        """Set the loop mode."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        queue.set_loop_mode(mode)

        await self._emit_event('loop_changed', chat_id, {
            'loop_mode': mode.value,
            'loop_label': mode.label_fa,
        })

        return mode

    async def cycle_loop_mode(self, chat_id: int) -> LoopMode:
        """Cycle to the next loop mode."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        mode = queue.cycle_loop_mode()

        await self._emit_event('loop_changed', chat_id, {
            'loop_mode': mode.value,
            'loop_label': mode.label_fa,
        })

        return mode

    async def set_shuffle(self, chat_id: int, mode: ShuffleMode) -> ShuffleMode:
        """Set shuffle on or off."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        queue.set_shuffle(mode)

        await self._emit_event('shuffle_changed', chat_id, {
            'shuffle': mode.value,
            'shuffle_label': mode.label_fa,
        })

        return mode

    async def toggle_shuffle(self, chat_id: int) -> ShuffleMode:
        """Toggle shuffle."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        mode = queue.toggle_shuffle()

        await self._emit_event('shuffle_changed', chat_id, {
            'shuffle': mode.value,
            'shuffle_label': mode.label_fa,
        })

        return mode

    async def set_volume(self, chat_id: int, volume: int) -> int:
        """Set the volume (0-200)."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        queue.volume.set(volume)

        await self._emit_event('volume_changed', chat_id, {
            'volume': queue.volume.volume,
            'is_muted': queue.volume.is_muted,
        })

        return queue.volume.volume

    async def increase_volume(self, chat_id: int, amount: int = 10) -> int:
        """Increase volume by a given amount."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        queue.volume.increase(amount)

        await self._emit_event('volume_changed', chat_id, {
            'volume': queue.volume.volume,
            'is_muted': queue.volume.is_muted,
        })

        return queue.volume.volume

    async def decrease_volume(self, chat_id: int, amount: int = 10) -> int:
        """Decrease volume by a given amount."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        queue.volume.decrease(amount)

        await self._emit_event('volume_changed', chat_id, {
            'volume': queue.volume.volume,
            'is_muted': queue.volume.is_muted,
        })

        return queue.volume.volume

    async def mute(self, chat_id: int) -> int:
        """Mute playback."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        queue.volume.mute()

        await self._emit_event('volume_changed', chat_id, {
            'volume': 0,
            'is_muted': True,
        })

        return 0

    async def unmute(self, chat_id: int) -> int:
        """Unmute playback."""
        self._ensure_started()
        queue = self.get_queue(chat_id)
        vol = queue.volume.unmute()

        await self._emit_event('volume_changed', chat_id, {
            'volume': vol,
            'is_muted': False,
        })

        return vol

    # ========================================
    # Status
    # ========================================

    async def get_status(self, chat_id: int) -> dict:
        """Get the full queue status for a chat."""
        if not self.has_queue(chat_id):
            return {
                'chat_id': chat_id,
                'state': QueueState.IDLE.value,
                'state_label': QueueState.IDLE.label_fa,
                'size': 0,
                'tracks': [],
            }

        queue = self.get_queue(chat_id)
        status = queue.to_dict()

        # Add position info from media player if playing
        if self._media_player and queue.state in (QueueState.PLAYING, QueueState.PAUSED):
            try:
                mp_status = await self._media_player.get_status(chat_id)
                status['position_seconds'] = mp_status.get('position_seconds')
                status['position_formatted'] = mp_status.get('position_formatted')
            except Exception:
                pass

        return status

    async def get_all_status(self) -> dict[int, dict]:
        """Get status of all queues."""
        result = {}
        for chat_id in list(self._queues.keys()):
            result[chat_id] = await self.get_status(chat_id)
        return result

    @property
    def active_count(self) -> int:
        """Number of chats with active playback."""
        return sum(
            1
            for q in self._queues.values()
            if q.state in (QueueState.PLAYING, QueueState.PAUSED)
        )

    # ========================================
    # Events
    # ========================================

    def on_event(self, handler: QueueEventHandler) -> None:
        """Subscribe to queue events."""
        self._event_handlers.append(handler)

    # ========================================
    # Internal: playback coordination
    # ========================================

    async def _play_entry(
        self,
        chat_id: int,
        entry: QueueEntry,
        is_skip: bool = False,
    ) -> None:
        """Play a specific queue entry via the media player."""
        queue = self.get_queue(chat_id)
        queue.set_state(QueueState.PLAYING)

        await self._emit_event('track_started', chat_id, {
            'track': entry.to_dict(),
            'is_skip': is_skip,
            'position': queue.current_position + 1,
            'queue_size': queue.size,
        })

        # Play via media player
        if self._media_player:
            try:
                source = MediaSource.from_string(entry.source.path, title=entry.display_title)
                info = await self._media_player.play(
                    chat_id=chat_id,
                    source=source,
                    quality=self._default_quality,
                )

                # Update entry with probed metadata
                entry.duration_seconds = info.duration_seconds
                entry.media_type = info.media_type

            except Exception as e:
                logger.error(
                    'Failed to play entry',
                    chat_id=chat_id,
                    title=entry.display_title,
                    error=str(e),
                    exc_info=True,
                )
                queue.set_state(QueueState.IDLE)
                await self._emit_event('playback_error', chat_id, {
                    'track': entry.to_dict(),
                    'error': str(e),
                })

    async def _resume_playback(self, chat_id: int) -> None:
        """Resume paused playback."""
        queue = self.get_queue(chat_id)

        if self._media_player:
            await self._media_player.resume(chat_id)

        queue.set_state(QueueState.PLAYING)

        await self._emit_event('resumed', chat_id, {
            'current_track': queue.get_current().to_dict() if queue.get_current() else None,
        })

    async def _on_media_player_event(self, event_data: dict) -> None:
        """
        Handle events from the MediaPlayerManager.

        When a track finishes (FINISHED event), auto-advance to the next.
        """
        event_type = event_data.get('event_type')
        chat_id = event_data.get('chat_id')

        if chat_id is None:
            return

        if event_type == 'finished':
            # Track finished — advance to next
            await self._on_track_finished(int(chat_id))

        elif event_type == 'error':
            # Playback error — try to skip to next
            logger.warning('Playback error, attempting skip', chat_id=chat_id)
            try:
                await self.skip(int(chat_id))
            except Exception as e:
                logger.error('Failed to skip after error', chat_id=chat_id, error=str(e))

    async def _on_track_finished(self, chat_id: int) -> None:
        """Handle track completion — advance to next or stop."""
        if self._shutdown:
            return

        lock = self._get_lock(chat_id)
        async with lock:
            queue = self.get_queue(chat_id)
            current = queue.get_current()

            await self._emit_event('track_finished', chat_id, {
                'track': current.to_dict() if current else None,
            })

            # Get next track (respects loop mode)
            next_entry = queue.get_next()

            if next_entry is None:
                # Queue exhausted
                queue.set_state(QueueState.IDLE)
                await self._emit_event('queue_finished', chat_id, {})
                logger.info('Queue finished', chat_id=chat_id)
                return

            # Play the next track
            await self._play_entry(chat_id, next_entry, is_skip=True)

    # ========================================
    # Internal helpers
    # ========================================

    def _ensure_started(self) -> None:
        if not self._started:
            raise QueueNotInitializedError()

    def _ensure_media_player(self) -> None:
        if self._media_player is None:
            raise MediaPlayerNotInitializedError()

    def _get_lock(self, chat_id: int) -> asyncio.Lock:
        if chat_id not in self._locks:
            self._locks[chat_id] = asyncio.Lock()
        return self._locks[chat_id]

    async def _emit_event(self, event_type: str, chat_id: int, data: dict) -> None:
        """Emit an event to all subscribers."""
        event_data = {
            'event_type': event_type,
            'chat_id': chat_id,
            **data,
        }

        for handler in self._event_handlers:
            try:
                await handler(event_data)
            except Exception as e:
                logger.warning(
                    'Queue event handler failed',
                    event_type=event_type,
                    error=str(e),
                )
