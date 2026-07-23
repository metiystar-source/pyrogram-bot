"""
manager.py

VoiceChatManager — the main orchestrator for voice chat connections.

Responsibilities:
- Join/leave voice chats
- Track connection state per chat
- Automatically reconnect on unexpected disconnects
- Monitor active connections for health
- Emit events for observers
- Coordinate with the underlying IVoiceChatClient

This is the ONLY class that handlers should interact with.
It hides all the complexity of reconnection, monitoring, and event emission.

SOLID:
- Single Responsibility: orchestrates voice chat lifecycle
- Dependency Inversion: depends on IVoiceChatClient abstraction
- Open/Closed: new event types and strategies can be added
"""

import asyncio
from datetime import datetime
from typing import Any, Optional

from pyrogram import Client

from bot.core.logger import logger
from bot.services.voice.client.client_interface import IVoiceChatClient
from bot.services.voice.client.factory import create_voice_chat_client
from bot.services.voice.events import (
    VoiceChatEvent,
    VoiceChatEventEmitter,
    VoiceChatEventType,
)
from bot.services.voice.exceptions import (
    VoiceChatAlreadyConnectedError,
    VoiceChatClientNotInitializedError,
    VoiceChatConnectionFailedError,
    VoiceChatError,
    VoiceChatNotConnectedError,
    VoiceChatReconnectionFailedError,
)
from bot.services.voice.monitor import VoiceChatMonitor
from bot.services.voice.reconnection import ReconnectionConfig, ReconnectionStrategy
from bot.services.voice.states import (
    VoiceChatState,
    can_transition,
    get_state_label,
    is_active_state,
)
from bot.utils.time_utils import utcnow


# ============================================
# Per-chat state tracking
# ============================================


class ChatConnectionInfo:
    """Tracks the state of a single chat's voice chat connection."""

    def __init__(self, chat_id: int) -> None:
        self.chat_id = chat_id
        self.state: VoiceChatState = VoiceChatState.IDLE
        self.last_joined_at: Optional[datetime] = None
        self.last_disconnected_at: Optional[datetime] = None
        self.reconnect_attempts: int = 0
        self.total_reconnects: int = 0
        self.last_error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            'chat_id': self.chat_id,
            'state': self.state.value,
            'state_label': get_state_label(self.state),
            'last_joined_at': self.last_joined_at.isoformat() if self.last_joined_at else None,
            'last_disconnected_at': self.last_disconnected_at.isoformat() if self.last_disconnected_at else None,
            'reconnect_attempts': self.reconnect_attempts,
            'total_reconnects': self.total_reconnects,
            'last_error': self.last_error,
        }


# ============================================
# Voice Chat Manager
# ============================================


class VoiceChatManager:
    """
    Main orchestrator for voice chat connections.

    Usage:
        manager = VoiceChatManager(pyrogram_client)
        await manager.start()
        await manager.join(chat_id=123)
        ...
        await manager.leave(chat_id=123)
        await manager.stop()
    """

    def __init__(
        self,
        pyrogram_client: Optional[Client] = None,
        voice_chat_client: Optional[IVoiceChatClient] = None,
        reconnection_config: Optional[ReconnectionConfig] = None,
        monitor_interval_seconds: float = 30.0,
    ) -> None:
        """
        Args:
            pyrogram_client: The Pyrogram Client (required for start())
            voice_chat_client: Inject a custom IVoiceChatClient (for testing).
                              If None, one will be created via factory.
            reconnection_config: Custom reconnection settings
            monitor_interval_seconds: How often to check connection health
        """
        self._pyrogram_client = pyrogram_client
        self._client = voice_chat_client or create_voice_chat_client()
        self._reconnection_config = reconnection_config or ReconnectionConfig()
        self._monitor_interval = monitor_interval_seconds

        # Per-chat state
        self._connections: dict[int, ChatConnectionInfo] = {}

        # Event emitter
        self.events = VoiceChatEventEmitter()

        # Monitor
        self._monitor = VoiceChatMonitor(
            check_interval_seconds=self._monitor_interval,
            reconnect_callback=self._handle_reconnect,
            check_callback=self._check_chat_health,
        )

        # Locks to prevent concurrent operations on the same chat
        self._chat_locks: dict[int, asyncio.Lock] = {}
        self._started = False
        self._start_lock = asyncio.Lock()

    # ========================================
    # Lifecycle
    # ========================================

    async def start(self, pyrogram_client: Optional[Client] = None) -> None:
        """
        Start the voice chat manager.

        Args:
            pyrogram_client: Pyrogram Client (if not provided in constructor)
        """
        async with self._start_lock:
            if self._started:
                logger.warning('VoiceChatManager already started')
                return

            if pyrogram_client:
                self._pyrogram_client = pyrogram_client

            if not self._pyrogram_client:
                raise VoiceChatClientNotInitializedError()

            logger.info('Starting VoiceChatManager...')

            # Start the underlying client
            await self._client.start(self._pyrogram_client)

            # Start the monitor
            await self._monitor.start()

            self._started = True
            logger.info('VoiceChatManager started successfully')

    async def stop(self) -> None:
        """Stop the manager and leave all voice chats."""
        if not self._started:
            return

        logger.info('Stopping VoiceChatManager...')

        # Stop the monitor first
        await self._monitor.stop()

        # Leave all active chats
        for chat_id in list(self._connections.keys()):
            try:
                await self.leave(chat_id, reason='shutdown')
            except Exception as e:
                logger.warning('Error leaving chat during shutdown', chat_id=chat_id, error=str(e))

        # Stop the underlying client
        await self._client.stop()

        self._started = False
        logger.info('VoiceChatManager stopped')

    # ========================================
    # Join / Leave
    # ========================================

    async def join(self, chat_id: int) -> bool:
        """
        Join the voice chat in the specified chat.

        Args:
            chat_id: Telegram chat ID

        Returns:
            True if joined successfully

        Raises:
            VoiceChatAlreadyConnectedError: if already connected
            VoiceChatNotFoundError: if no voice chat exists
            VoiceChatConnectionFailedError: if connection fails
        """
        self._ensure_started()

        lock = self._get_chat_lock(chat_id)
        async with lock:
            info = self._get_or_create_info(chat_id)

            # Check current state
            if info.state == VoiceChatState.CONNECTED:
                raise VoiceChatAlreadyConnectedError(chat_id)

            if is_active_state(info.state) and info.state != VoiceChatState.ERROR:
                raise VoiceChatError(
                    f'نمی‌توان در حالت {get_state_label(info.state)} به voice chat متصل شد',
                    chat_id,
                )

            # Transition to CONNECTING
            await self._set_state(chat_id, VoiceChatState.CONNECTING)

            try:
                success = await self._client.join(chat_id)
                if not success:
                    raise VoiceChatConnectionFailedError(chat_id, 'client returned False')

                # Success!
                info.last_joined_at = utcnow()
                info.reconnect_attempts = 0
                info.last_error = None
                await self._set_state(chat_id, VoiceChatState.CONNECTED)

                # Start monitoring this chat
                self._monitor.add_chat(chat_id)

                # Emit event
                await self.events.emit(VoiceChatEvent(
                    event_type=VoiceChatEventType.JOINED,
                    chat_id=chat_id,
                    new_state=VoiceChatState.CONNECTED,
                ))

                logger.info('Voice chat joined', chat_id=chat_id)
                return True

            except VoiceChatError:
                # Re-raise our own errors
                await self._set_state(
                    chat_id,
                    VoiceChatState.ERROR,
                    reason='join failed',
                )
                raise
            except Exception as e:
                info.last_error = str(e)
                await self._set_state(
                    chat_id,
                    VoiceChatState.ERROR,
                    reason=str(e),
                )
                raise VoiceChatConnectionFailedError(chat_id, str(e)) from e

    async def leave(self, chat_id: int, reason: str = 'manual') -> bool:
        """
        Leave the voice chat in the specified chat.

        Args:
            chat_id: Telegram chat ID
            reason: Why we're leaving (for logging/events)

        Returns:
            True if left successfully, False if wasn't connected
        """
        self._ensure_started()

        lock = self._get_chat_lock(chat_id)
        async with lock:
            info = self._get_or_create_info(chat_id)

            if info.state == VoiceChatState.IDLE:
                return False

            # Stop monitoring
            self._monitor.remove_chat(chat_id)

            # Transition to DISCONNECTING
            await self._set_state(chat_id, VoiceChatState.DISCONNECTING)

            try:
                await self._client.leave(chat_id)
            except Exception as e:
                logger.warning('Error during leave', chat_id=chat_id, error=str(e))

            info.last_disconnected_at = utcnow()
            info.reconnect_attempts = 0
            await self._set_state(chat_id, VoiceChatState.IDLE)

            # Emit event
            await self.events.emit(VoiceChatEvent(
                event_type=VoiceChatEventType.LEFT,
                chat_id=chat_id,
                new_state=VoiceChatState.IDLE,
                reason=reason,
            ))

            logger.info('Voice chat left', chat_id=chat_id, reason=reason)
            return True

    # ========================================
    # Reconnection
    # ========================================

    async def _handle_reconnect(self, chat_id: int) -> bool:
        """
        Attempt to reconnect to a chat after a disconnect.

        Called by the monitor when it detects a lost connection.

        Returns:
            True if reconnection succeeded
        """
        info = self._get_or_create_info(chat_id)

        # Check if we're actually still connected (avoid stale state)
        if info.state == VoiceChatState.CONNECTED:
            try:
                still_connected = await self._client.is_connected(chat_id)
                if still_connected:
                    # Already reconnected by something else
                    return True
                # State is stale — actually disconnected
                # Fall through to reconnection logic
            except Exception:
                # If check fails, assume disconnected and try to reconnect
                pass

        # Transition to RECONNECTING
        await self._set_state(chat_id, VoiceChatState.RECONNECTING)

        strategy = ReconnectionStrategy(self._reconnection_config)

        logger.info(
            'Starting reconnection sequence',
            chat_id=chat_id,
            max_attempts=self._reconnection_config.max_attempts,
            upcoming_delays=strategy.get_upcoming_delays(),
        )

        for attempt_num, delay in strategy:
            info.reconnect_attempts = attempt_num

            # Emit reconnect attempt event
            await self.events.emit(VoiceChatEvent(
                event_type=VoiceChatEventType.RECONNECT_ATTEMPT,
                chat_id=chat_id,
                new_state=VoiceChatState.RECONNECTING,
                attempt=attempt_num,
                metadata={'delay_seconds': delay},
            ))

            logger.info(
                'Reconnect attempt',
                chat_id=chat_id,
                attempt=attempt_num,
                max_attempts=self._reconnection_config.max_attempts,
                delay_seconds=round(delay, 2),
            )

            # Wait before attempting
            await asyncio.sleep(delay)

            try:
                # Try to leave first (in case of stale connection)
                try:
                    await self._client.leave(chat_id)
                except Exception:
                    pass  # ignore — we're reconnecting anyway

                # Try to join
                success = await self._client.join(chat_id)

                if success:
                    info.last_joined_at = utcnow()
                    info.reconnect_attempts = 0
                    info.total_reconnects += 1
                    info.last_error = None
                    await self._set_state(chat_id, VoiceChatState.CONNECTED)

                    await self.events.emit(VoiceChatEvent(
                        event_type=VoiceChatEventType.RECONNECT_SUCCESS,
                        chat_id=chat_id,
                        new_state=VoiceChatState.CONNECTED,
                        attempt=attempt_num,
                    ))

                    logger.info('Reconnect succeeded', chat_id=chat_id, attempt=attempt_num)
                    return True

            except Exception as e:
                info.last_error = str(e)
                logger.warning(
                    'Reconnect attempt failed',
                    chat_id=chat_id,
                    attempt=attempt_num,
                    error=str(e),
                )

        # All attempts exhausted
        await self._set_state(
            chat_id,
            VoiceChatState.ERROR,
            reason='reconnection exhausted',
        )

        await self.events.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.RECONNECT_FAILED,
            chat_id=chat_id,
            new_state=VoiceChatState.ERROR,
            attempt=strategy.current_attempt,
        ))

        logger.error(
            'Reconnection failed after all attempts',
            chat_id=chat_id,
            attempts=self._reconnection_config.max_attempts,
        )

        # Stop monitoring this chat
        self._monitor.remove_chat(chat_id)

        return False

    async def reconnect(self, chat_id: int) -> bool:
        """
        Manually trigger a reconnection.

        Returns:
            True if reconnection succeeded
        """
        return await self._handle_reconnect(chat_id)

    # ========================================
    # Status & Monitoring
    # ========================================

    async def get_status(self, chat_id: int) -> dict[str, Any]:
        """
        Get the status of a chat's voice chat connection.

        Returns a dict with state, timestamps, and reconnect info.
        """
        info = self._connections.get(chat_id)
        if not info:
            return {
                'chat_id': chat_id,
                'state': VoiceChatState.IDLE.value,
                'state_label': get_state_label(VoiceChatState.IDLE),
                'connected': False,
            }

        status = info.to_dict()
        status['connected'] = info.state == VoiceChatState.CONNECTED

        # Check live connection status
        if info.state == VoiceChatState.CONNECTED:
            try:
                is_still_connected = await self._client.is_connected(chat_id)
                status['verified_connected'] = is_still_connected
            except Exception:
                status['verified_connected'] = None

        return status

    async def get_all_status(self) -> dict[int, dict[str, Any]]:
        """Get the status of all known chat connections."""
        result = {}
        for chat_id in list(self._connections.keys()):
            result[chat_id] = await self.get_status(chat_id)
        return result

    async def _check_chat_health(self, chat_id: int) -> bool:
        """
        Health check callback for the monitor.

        Returns True if the chat is still connected, False otherwise.
        """
        info = self._connections.get(chat_id)
        if not info or info.state != VoiceChatState.CONNECTED:
            return False

        try:
            return await self._client.is_connected(chat_id)
        except Exception as e:
            logger.warning(
                'Health check failed',
                chat_id=chat_id,
                error=str(e),
            )
            return False

    @property
    def is_started(self) -> bool:
        return self._started

    @property
    def active_chat_count(self) -> int:
        """Number of chats currently in CONNECTED state."""
        return sum(
            1
            for info in self._connections.values()
            if info.state == VoiceChatState.CONNECTED
        )

    @property
    def monitored_chat_count(self) -> int:
        """Number of chats being monitored."""
        return self._monitor.monitored_chat_count

    # ========================================
    # Helpers
    # ========================================

    def _ensure_started(self) -> None:
        if not self._started:
            raise VoiceChatClientNotInitializedError()

    def _get_chat_lock(self, chat_id: int) -> asyncio.Lock:
        """Get or create a lock for a chat (prevents concurrent ops)."""
        if chat_id not in self._chat_locks:
            self._chat_locks[chat_id] = asyncio.Lock()
        return self._chat_locks[chat_id]

    def _get_or_create_info(self, chat_id: int) -> ChatConnectionInfo:
        if chat_id not in self._connections:
            self._connections[chat_id] = ChatConnectionInfo(chat_id)
        return self._connections[chat_id]

    async def _set_state(
        self,
        chat_id: int,
        new_state: VoiceChatState,
        reason: Optional[str] = None,
    ) -> None:
        """Transition to a new state, with validation and event emission."""
        info = self._get_or_create_info(chat_id)
        old_state = info.state

        if not can_transition(old_state, new_state):
            logger.warning(
                'Invalid state transition attempted',
                chat_id=chat_id,
                from_state=old_state.value,
                to_state=new_state.value,
            )
            # Force the transition anyway (we don't want to get stuck)
            # But log it as a warning

        info.state = new_state

        logger.debug(
            'State transition',
            chat_id=chat_id,
            from_state=old_state.value,
            to_state=new_state.value,
            reason=reason,
        )

        # Emit state change event
        await self.events.emit(VoiceChatEvent(
            event_type=VoiceChatEventType.STATE_CHANGED,
            chat_id=chat_id,
            previous_state=old_state,
            new_state=new_state,
            reason=reason,
        ))

    # ========================================
    # Event subscription convenience
    # ========================================

    def on_joined(self, handler) -> None:
        """Subscribe to JOINED events."""
        self.events.on(VoiceChatEventType.JOINED, handler)

    def on_left(self, handler) -> None:
        """Subscribe to LEFT events."""
        self.events.on(VoiceChatEventType.LEFT, handler)

    def on_disconnected(self, handler) -> None:
        """Subscribe to DISCONNECTED events."""
        self.events.on(VoiceChatEventType.DISCONNECTED, handler)

    def on_reconnect_attempt(self, handler) -> None:
        """Subscribe to RECONNECT_ATTEMPT events."""
        self.events.on(VoiceChatEventType.RECONNECT_ATTEMPT, handler)

    def on_reconnect_success(self, handler) -> None:
        """Subscribe to RECONNECT_SUCCESS events."""
        self.events.on(VoiceChatEventType.RECONNECT_SUCCESS, handler)

    def on_reconnect_failed(self, handler) -> None:
        """Subscribe to RECONNECT_FAILED events."""
        self.events.on(VoiceChatEventType.RECONNECT_FAILED, handler)

    def on_error(self, handler) -> None:
        """Subscribe to ERROR events."""
        self.events.on(VoiceChatEventType.ERROR, handler)
