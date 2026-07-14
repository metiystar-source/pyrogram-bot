"""
monitor.py

Voice chat connection monitor.

Periodically checks the health of all active voice chat connections.
If a connection has dropped (e.g. due to network issues), the monitor
triggers the reconnection logic in VoiceChatManager.

Features:
- Periodic health checks (configurable interval)
- Detects silent disconnections
- Triggers reconnection automatically
- Stops cleanly when the manager shuts down

SOLID:
- Single Responsibility: only monitors and reports
- Dependency Inversion: depends on VoiceChatManager via callback
"""

import asyncio
from typing import Awaitable, Callable, Optional

from bot.core.logger import logger
from bot.services.voice.states import VoiceChatState


# Type for the reconnection trigger callback
ReconnectTrigger = Callable[[int], Awaitable[bool]]


class VoiceChatMonitor:
    """
    Periodically monitors active voice chat connections.

    The monitor runs as a background asyncio task. It calls
    `check_callback(chat_id)` for each active chat. If the callback
    returns False (connection lost), it calls `reconnect_callback(chat_id)`.
    """

    def __init__(
        self,
        check_interval_seconds: float = 30.0,
        reconnect_callback: Optional[ReconnectTrigger] = None,
        check_callback: Optional[Callable[[int], Awaitable[bool]]] = None,
    ) -> None:
        """
        Args:
            check_interval_seconds: How often to check each chat (default: 30s)
            reconnect_callback: Async function to call when a disconnect is detected
            check_callback: Async function that returns True if chat_id is still connected
        """
        self._check_interval = check_interval_seconds
        self._reconnect_callback = reconnect_callback
        self._check_callback = check_callback
        self._monitored_chats: set[int] = set()
        self._monitor_task: Optional[asyncio.Task[None]] = None
        self._running = False
        self._stop_event = asyncio.Event()

    def add_chat(self, chat_id: int) -> None:
        """Start monitoring a chat."""
        self._monitored_chats.add(chat_id)
        logger.info('Monitor: added chat', chat_id=chat_id, total=len(self._monitored_chats))

    def remove_chat(self, chat_id: int) -> None:
        """Stop monitoring a chat."""
        self._monitored_chats.discard(chat_id)
        logger.info('Monitor: removed chat', chat_id=chat_id, total=len(self._monitored_chats))

    async def start(self) -> None:
        """Start the monitor background task."""
        if self._running:
            return

        self._running = True
        self._stop_event.clear()
        self._monitor_task = asyncio.create_task(self._monitor_loop())
        logger.info(
            'Voice chat monitor started',
            check_interval=self._check_interval,
        )

    async def stop(self) -> None:
        """Stop the monitor background task."""
        if not self._running:
            return

        self._running = False
        self._stop_event.set()

        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
            self._monitor_task = None

        logger.info('Voice chat monitor stopped')

    async def _monitor_loop(self) -> None:
        """The main monitor loop (runs as a background task)."""
        logger.info('Monitor loop started')

        while self._running:
            try:
                # Wait for the check interval or stop signal
                try:
                    await asyncio.wait_for(
                        self._stop_event.wait(),
                        timeout=self._check_interval,
                    )
                    # If we get here, stop was signaled
                    break
                except asyncio.TimeoutError:
                    pass  # Time for a health check

                # Run health checks
                await self._run_checks()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error('Monitor loop error', error=str(e), exc_info=True)
                # Don't crash the loop on unexpected errors
                await asyncio.sleep(5.0)

        logger.info('Monitor loop ended')

    async def _run_checks(self) -> None:
        """Run a health check on all monitored chats."""
        if not self._monitored_chats:
            return

        # Snapshot the set to avoid mutation during iteration
        chats_to_check = list(self._monitored_chats)

        logger.debug(
            'Monitor: checking chats',
            count=len(chats_to_check),
            chats=chats_to_check,
        )

        for chat_id in chats_to_check:
            try:
                # Use the check callback if provided
                if self._check_callback:
                    is_healthy = await self._check_callback(chat_id)
                else:
                    is_healthy = True  # no callback = assume healthy

                if not is_healthy:
                    logger.warning(
                        'Monitor: detected disconnect, triggering reconnect',
                        chat_id=chat_id,
                    )
                    await self._trigger_reconnect(chat_id)

            except Exception as e:
                logger.error(
                    'Monitor: health check failed for chat',
                    chat_id=chat_id,
                    error=str(e),
                )

    async def _trigger_reconnect(self, chat_id: int) -> None:
        """Trigger reconnection for a chat."""
        if not self._reconnect_callback:
            logger.warning('Monitor: no reconnect callback registered', chat_id=chat_id)
            return

        try:
            success = await self._reconnect_callback(chat_id)
            if success:
                logger.info('Monitor: reconnect succeeded', chat_id=chat_id)
            else:
                logger.warning('Monitor: reconnect failed', chat_id=chat_id)
                # Stop monitoring if reconnect failed
                self._monitored_chats.discard(chat_id)
        except Exception as e:
            logger.error(
                'Monitor: reconnect callback raised',
                chat_id=chat_id,
                error=str(e),
                exc_info=True,
            )
            self._monitored_chats.discard(chat_id)

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def monitored_chat_count(self) -> int:
        return len(self._monitored_chats)

    @property
    def monitored_chats(self) -> set[int]:
        """Return a copy of the monitored chat IDs."""
        return set(self._monitored_chats)
