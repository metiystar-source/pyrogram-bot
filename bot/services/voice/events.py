"""
events.py

Voice chat event system.

Provides:
- VoiceChatEvent: base event dataclass
- Specific event types (Joined, Left, Disconnected, ReconnectAttempt, etc.)
- VoiceChatEventEmitter: pub/sub for events

Handlers and observers can subscribe to events for:
- Logging
- UI updates
- Metrics collection
- Triggering downstream actions (e.g. auto-play)

SOLID:
- Single Responsibility: each event represents one occurrence
- Open/Closed: new event types can be added without modifying observers
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Awaitable, Callable, Optional
from enum import Enum

from bot.services.voice.states import VoiceChatState


# ============================================
# Event Types
# ============================================

class VoiceChatEventType(str, Enum):
    """Types of voice chat events."""

    STATE_CHANGED = 'state_changed'
    JOINED = 'joined'
    LEFT = 'left'
    DISCONNECTED = 'disconnected'  # unexpected
    RECONNECT_ATTEMPT = 'reconnect_attempt'
    RECONNECT_SUCCESS = 'reconnect_success'
    RECONNECT_FAILED = 'reconnect_failed'
    ERROR = 'error'
    MONITOR_CHECK = 'monitor_check'


# ============================================
# Event Data
# ============================================

@dataclass(frozen=True)
class VoiceChatEvent:
    """Base voice chat event."""

    event_type: VoiceChatEventType
    chat_id: int
    timestamp: datetime = field(default_factory=datetime.utcnow)
    previous_state: Optional[VoiceChatState] = None
    new_state: Optional[VoiceChatState] = None
    reason: Optional[str] = None
    attempt: Optional[int] = None  # for reconnect attempts
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize event to a dictionary (for logging)."""
        return {
            'event_type': self.event_type.value,
            'chat_id': self.chat_id,
            'timestamp': self.timestamp.isoformat(),
            'previous_state': self.previous_state.value if self.previous_state else None,
            'new_state': self.new_state.value if self.new_state else None,
            'reason': self.reason,
            'attempt': self.attempt,
            'metadata': self.metadata,
        }


# ============================================
# Event Handler Type
# ============================================

# Async event handler function type
VoiceChatEventHandler = Callable[[VoiceChatEvent], Awaitable[None]]


# ============================================
# Event Emitter (Pub/Sub)
# ============================================

class VoiceChatEventEmitter:
    """
    Async event emitter for voice chat events.

    Subscribers are async functions called in order.
    Exceptions in one handler don't block others.
    """

    def __init__(self) -> None:
        self._handlers: dict[VoiceChatEventType, list[VoiceChatEventHandler]] = {}
        self._global_handlers: list[VoiceChatEventHandler] = []

    def on(
        self,
        event_type: VoiceChatEventType | None,
        handler: VoiceChatEventHandler,
    ) -> None:
        """
        Subscribe a handler to an event type.

        If event_type is None, the handler is called for ALL events.
        """
        if event_type is None:
            self._global_handlers.append(handler)
        else:
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            self._handlers[event_type].append(handler)

    def off(
        self,
        event_type: VoiceChatEventType | None,
        handler: VoiceChatEventHandler,
    ) -> None:
        """Unsubscribe a handler."""
        if event_type is None:
            if handler in self._global_handlers:
                self._global_handlers.remove(handler)
        elif event_type in self._handlers:
            if handler in self._handlers[event_type]:
                self._handlers[event_type].remove(handler)

    async def emit(self, event: VoiceChatEvent) -> None:
        """
        Emit an event to all subscribers.

        Handlers are called sequentially (awaited in order).
        Handler exceptions are caught and logged.
        """
        # Type-specific handlers
        handlers = self._handlers.get(event.event_type, [])
        # Plus global handlers
        all_handlers = [*handlers, *self._global_handlers]

        for handler in all_handlers:
            try:
                await handler(event)
            except Exception as e:
                # Don't let one failing handler break others
                # Log it but continue
                import logging
                logging.getLogger(__name__).error(
                    'Voice chat event handler failed',
                    extra={
                        'event_type': event.event_type.value,
                        'chat_id': event.chat_id,
                        'error': str(e),
                    },
                    exc_info=True,
                )

    def clear(self) -> None:
        """Remove all handlers."""
        self._handlers.clear()
        self._global_handlers.clear()
