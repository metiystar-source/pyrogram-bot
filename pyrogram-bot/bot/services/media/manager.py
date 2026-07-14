"""
manager.py

MediaPlayerManager — the main orchestrator for media playback.

Responsibilities:
- Validate media sources before playing
- Create and manage FFmpegPlayer instances
- Coordinate with ResourceManager for lifecycle
- Provide play/pause/resume/stop/seek operations
- Track playback state per chat
- Emit events for observers (started, stopped, finished, error)

This is the ONLY class that handlers should interact with.

SOLID:
- Single Responsibility: orchestrates media playback
- Dependency Inversion: depends on IMediaPlayer and MediaValidator abstractions
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Awaitable, Optional

from bot.core.logger import logger
from bot.services.media.exceptions import (
    MediaPlayerAlreadyPlayingError,
    MediaPlayerNotPlayingError,
    MediaPlayerNotInitializedError,
)
from bot.services.media.media_source import MediaInfo, MediaSource
from bot.services.media.media_types import MediaQuality, MediaLimits, DEFAULT_LIMITS
from bot.services.media.media_validator import MediaValidator
from bot.services.media.player.factory import create_media_player
from bot.services.media.player.player_interface import IMediaPlayer
from bot.services.media.resource_manager import ResourceManager
from bot.services.media.states import (
    MediaPlayerState,
    can_transition,
    get_state_label,
    is_playback_state,
)


# ============================================
# Per-chat playback state
# ============================================


@dataclass
class PlaybackInfo:
    """Tracks the state of playback in a single chat."""

    chat_id: int
    state: MediaPlayerState = MediaPlayerState.IDLE
    media_info: Optional[MediaInfo] = None
    quality: MediaQuality = MediaQuality.MEDIUM
    started_at: Optional[datetime] = None
    paused_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error: Optional[str] = None

    # Stream task that reads from player and sends to voice chat
    stream_task: Optional[asyncio.Task[None]] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            'chat_id': self.chat_id,
            'state': self.state.value,
            'state_label': get_state_label(self.state),
            'media': self.media_info.to_dict() if self.media_info else None,
            'quality': self.quality.value,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'paused_at': self.paused_at.isoformat() if self.paused_at else None,
            'finished_at': self.finished_at.isoformat() if self.finished_at else None,
            'error': self.error,
        }


# ============================================
# Event types
# ============================================

class PlaybackEventType:
    STARTED = 'started'
    PAUSED = 'paused'
    RESUMED = 'resumed'
    STOPPED = 'stopped'
    FINISHED = 'finished'
    ERROR = 'error'
    STATE_CHANGED = 'state_changed'


# Type for stream sink callback
StreamSink = Callable[[int, bytes], Awaitable[None]]
EventHandler = Callable[[dict[str, Any]], Awaitable[None]]


# ============================================
# MediaPlayerManager
# ============================================


class MediaPlayerManager:
    """
    Main orchestrator for media playback.

    Usage:
        manager = MediaPlayerManager(
            stream_sink=lambda chat_id, data: voice_chat.send_audio(chat_id, data),
        )
        await manager.start()
        await manager.play(chat_id, MediaSource.from_file('/path/to/song.mp3'))
        ...
        await manager.stop(chat_id)
        await manager.shutdown()
    """

    def __init__(
        self,
        stream_sink: Optional[StreamSink] = None,
        validator: Optional[MediaValidator] = None,
        resource_manager: Optional[ResourceManager] = None,
        limits: Optional[MediaLimits] = None,
        use_mock_player: bool = False,
    ) -> None:
        """
        Args:
            stream_sink: Async callback that receives (chat_id, audio_bytes).
                        Typically sends bytes to the voice chat.
            validator: Custom MediaValidator (for testing)
            resource_manager: Custom ResourceManager (for testing)
            limits: Media limits
            use_mock_player: If True, use MockPlayer instead of FFmpegPlayer
        """
        self._stream_sink = stream_sink
        self._limits = limits or DEFAULT_LIMITS
        self._validator = validator or MediaValidator(self._limits)
        self._resource_manager = resource_manager or ResourceManager(self._limits)
        self._use_mock_player = use_mock_player

        # Per-chat state
        self._playback: dict[int, PlaybackInfo] = {}

        # Per-chat locks
        self._locks: dict[int, asyncio.Lock] = {}

        # Event handlers
        self._event_handlers: list[EventHandler] = []

        self._started = False
        self._shutdown = False

    # ========================================
    # Lifecycle
    # ========================================

    async def start(self) -> None:
        """Start the media player manager."""
        if self._started:
            return

        logger.info('Starting MediaPlayerManager...')

        # Start periodic cleanup
        await self._resource_manager.start_periodic_cleanup(interval_seconds=60.0)

        self._started = True
        logger.info('MediaPlayerManager started')

    async def shutdown(self) -> None:
        """Stop all playback and clean up resources."""
        if not self._started:
            return

        logger.info('Shutting down MediaPlayerManager...')
        self._shutdown = True

        # Stop all playback
        for chat_id in list(self._playback.keys()):
            try:
                await self.stop(chat_id, reason='shutdown')
            except Exception as e:
                logger.warning('Error stopping playback during shutdown', chat_id=chat_id, error=str(e))

        # Clean up all resources
        await self._resource_manager.cleanup_all()

        self._started = False
        logger.info('MediaPlayerManager shut down')

    # ========================================
    # Playback operations
    # ========================================

    async def play(
        self,
        chat_id: int,
        source: MediaSource,
        quality: MediaQuality = MediaQuality.MEDIUM,
    ) -> MediaInfo:
        """
        Start playing a media source in a chat.

        Args:
            chat_id: Telegram chat ID
            source: Media source (file or URL)
            quality: Quality preset

        Returns:
            MediaInfo with parsed metadata

        Raises:
            MediaPlayerAlreadyPlayingError: if something is already playing
            MediaNotFoundError: if the source doesn't exist
            MediaNotSupportedError: if the format is not supported
            ResourceLimitExceededError: if too many concurrent streams
        """
        self._ensure_started()

        lock = self._get_lock(chat_id)
        async with lock:
            info = self._get_or_create_info(chat_id)

            # Check if already playing
            if is_playback_state(info.state):
                raise MediaPlayerAlreadyPlayingError(chat_id)

            # Transition to LOADING
            await self._set_state(chat_id, MediaPlayerState.LOADING)

            try:
                # 1. Validate the media
                media_info = await self._validator.validate(source)

                # 2. Create a player
                player = create_media_player(force_mock=self._use_mock_player)

                # 3. Register with resource manager
                await self._resource_manager.register(chat_id, player)

                # 4. Start the player
                await player.start(media_info, quality)

                # 5. Update state
                info.media_info = media_info
                info.quality = quality
                info.started_at = datetime.utcnow()
                info.error = None

                # 6. Transition to PLAYING
                await self._set_state(chat_id, MediaPlayerState.PLAYING)

                # 7. Start the stream task (reads from player, sends to sink)
                if self._stream_sink:
                    info.stream_task = asyncio.create_task(
                        self._stream_loop(chat_id, player)
                    )

                # 8. Emit event
                await self._emit_event(PlaybackEventType.STARTED, info)

                logger.info(
                    'Playback started',
                    chat_id=chat_id,
                    media=media_info.source.display_name,
                    duration=media_info.duration_formatted,
                )

                return media_info

            except Exception as e:
                # On failure, transition to ERROR
                info.error = str(e)
                await self._set_state(chat_id, MediaPlayerState.ERROR, reason=str(e))
                await self._resource_manager.unregister(chat_id)
                raise

    async def stop(self, chat_id: int, reason: str = 'manual') -> None:
        """Stop playback in a chat."""
        self._ensure_started()

        lock = self._get_lock(chat_id)
        async with lock:
            info = self._playback.get(chat_id)

            if not info or info.state == MediaPlayerState.IDLE:
                return  # Nothing to stop

            await self._set_state(chat_id, MediaPlayerState.STOPPING)

            # Cancel the stream task
            if info.stream_task and not info.stream_task.done():
                info.stream_task.cancel()
                try:
                    await info.stream_task
                except asyncio.CancelledError:
                    pass

            # Dispose the player
            await self._resource_manager.unregister(chat_id)

            info.finished_at = datetime.utcnow()
            await self._set_state(chat_id, MediaPlayerState.IDLE)

            await self._emit_event(PlaybackEventType.STOPPED, info, reason=reason)

            logger.info('Playback stopped', chat_id=chat_id, reason=reason)

    async def pause(self, chat_id: int) -> None:
        """Pause playback in a chat."""
        self._ensure_started()

        lock = self._get_lock(chat_id)
        async with lock:
            info = self._playback.get(chat_id)

            if not info or info.state != MediaPlayerState.PLAYING:
                raise MediaPlayerNotPlayingError(chat_id)

            player = await self._resource_manager.get(chat_id)
            if player:
                await player.pause()

            info.paused_at = datetime.utcnow()
            await self._set_state(chat_id, MediaPlayerState.PAUSED)

            await self._emit_event(PlaybackEventType.PAUSED, info)

            logger.info('Playback paused', chat_id=chat_id)

    async def resume(self, chat_id: int) -> None:
        """Resume paused playback."""
        self._ensure_started()

        lock = self._get_lock(chat_id)
        async with lock:
            info = self._playback.get(chat_id)

            if not info or info.state != MediaPlayerState.PAUSED:
                raise MediaPlayerNotPlayingError(chat_id)

            player = await self._resource_manager.get(chat_id)
            if player:
                await player.resume()

            info.paused_at = None
            await self._set_state(chat_id, MediaPlayerState.PLAYING)

            await self._emit_event(PlaybackEventType.RESUMED, info)

            logger.info('Playback resumed', chat_id=chat_id)

    # ========================================
    # Status
    # ========================================

    async def get_status(self, chat_id: int) -> dict[str, Any]:
        """Get playback status for a chat."""
        info = self._playback.get(chat_id)
        if not info:
            return {
                'chat_id': chat_id,
                'state': MediaPlayerState.IDLE.value,
                'state_label': get_state_label(MediaPlayerState.IDLE),
                'playing': False,
            }

        result = info.to_dict()
        result['playing'] = info.state == MediaPlayerState.PLAYING

        # Get position if playing
        if info.state in (MediaPlayerState.PLAYING, MediaPlayerState.PAUSED):
            player = await self._resource_manager.get(chat_id)
            if player:
                try:
                    position = await player.get_position_seconds()
                    result['position_seconds'] = position
                    if info.media_info:
                        result['position_formatted'] = self._format_position(position)
                except Exception:
                    pass

        return result

    async def get_all_status(self) -> dict[int, dict[str, Any]]:
        """Get status of all active playback sessions."""
        result = {}
        for chat_id in list(self._playback.keys()):
            result[chat_id] = await self.get_status(chat_id)
        return result

    @property
    def active_count(self) -> int:
        """Number of chats with active playback."""
        return sum(
            1
            for info in self._playback.values()
            if info.state in (MediaPlayerState.PLAYING, MediaPlayerState.PAUSED)
        )

    # ========================================
    # Events
    # ========================================

    def on_event(self, handler: EventHandler) -> None:
        """Subscribe to playback events."""
        self._event_handlers.append(handler)

    # ========================================
    # Internal helpers
    # ========================================

    def _ensure_started(self) -> None:
        if not self._started:
            raise MediaPlayerNotInitializedError()

    def _get_lock(self, chat_id: int) -> asyncio.Lock:
        if chat_id not in self._locks:
            self._locks[chat_id] = asyncio.Lock()
        return self._locks[chat_id]

    def _get_or_create_info(self, chat_id: int) -> PlaybackInfo:
        if chat_id not in self._playback:
            self._playback[chat_id] = PlaybackInfo(chat_id=chat_id)
        return self._playback[chat_id]

    async def _set_state(
        self,
        chat_id: int,
        new_state: MediaPlayerState,
        reason: Optional[str] = None,
    ) -> None:
        info = self._get_or_create_info(chat_id)
        old_state = info.state

        if not can_transition(old_state, new_state):
            logger.warning(
                'Invalid state transition',
                chat_id=chat_id,
                from_state=old_state.value,
                to_state=new_state.value,
            )

        info.state = new_state
        await self._emit_event(
            PlaybackEventType.STATE_CHANGED,
            info,
            reason=reason,
            previous_state=old_state.value,
        )

    async def _stream_loop(self, chat_id: int, player: IMediaPlayer) -> None:
        """
        Background task that reads audio from the player and sends to the sink.

        This loop ends when:
        - The player finishes (EOF)
        - The task is cancelled (stop)
        - An error occurs
        """
        info = self._playback.get(chat_id)
        if not info:
            return

        try:
            async for chunk in player.read_chunk():
                if self._shutdown:
                    break

                try:
                    await self._stream_sink(chat_id, chunk)  # type: ignore
                except Exception as e:
                    logger.error(
                        'Stream sink error',
                        chat_id=chat_id,
                        error=str(e),
                    )
                    break

            # Playback finished naturally (EOF)
            logger.info('Playback finished naturally', chat_id=chat_id)

            info.finished_at = datetime.utcnow()
            await self._set_state(chat_id, MediaPlayerState.IDLE)
            await self._resource_manager.unregister(chat_id)
            await self._emit_event(PlaybackEventType.FINISHED, info)

        except asyncio.CancelledError:
            # Expected when stop() is called
            logger.debug('Stream loop cancelled', chat_id=chat_id)
            raise

        except Exception as e:
            logger.error(
                'Stream loop error',
                chat_id=chat_id,
                error=str(e),
                exc_info=True,
            )

            info.error = str(e)
            await self._set_state(chat_id, MediaPlayerState.ERROR, reason=str(e))
            await self._resource_manager.unregister(chat_id)
            await self._emit_event(PlaybackEventType.ERROR, info, reason=str(e))

    async def _emit_event(
        self,
        event_type: str,
        info: PlaybackInfo,
        reason: Optional[str] = None,
        **extra: Any,
    ) -> None:
        """Emit an event to all subscribers."""
        event_data = {
            'event_type': event_type,
            'chat_id': info.chat_id,
            'state': info.state.value,
            'media': info.media_info.to_dict() if info.media_info else None,
            'timestamp': datetime.utcnow().isoformat(),
            'reason': reason,
            **extra,
        }

        for handler in self._event_handlers:
            try:
                await handler(event_data)
            except Exception as e:
                logger.warning(
                    'Event handler failed',
                    event_type=event_type,
                    error=str(e),
                )

    @staticmethod
    def _format_position(seconds: float) -> str:
        """Format seconds as MM:SS or HH:MM:SS."""
        total = int(seconds)
        h = total // 3600
        m = (total % 3600) // 60
        s = total % 60

        if h > 0:
            return f'{h:02d}:{m:02d}:{s:02d}'
        return f'{m:02d}:{s:02d}'
