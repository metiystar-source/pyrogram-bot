"""
states.py

Voice chat connection state machine.

States:
  IDLE        → no active connection
  CONNECTING  → join in progress
  CONNECTED   → successfully joined
  RECONNECTING → trying to reconnect after a disconnect
  DISCONNECTING → graceful leave in progress
  ERROR       → unrecoverable error state

Transitions:
  IDLE → CONNECTING → CONNECTED
  CONNECTED → RECONNECTING → CONNECTED (recovery success)
  CONNECTED → RECONNECTING → ERROR (recovery failed)
  CONNECTED → DISCONNECTING → IDLE (graceful leave)
  Any → ERROR (unrecoverable)

SOLID:
- Single Responsibility: only defines states and transitions
"""

import enum
from typing import Set


class VoiceChatState(str, enum.Enum):
    """Voice chat connection states."""

    IDLE = 'idle'
    CONNECTING = 'connecting'
    CONNECTED = 'connected'
    RECONNECTING = 'reconnecting'
    DISCONNECTING = 'disconnecting'
    ERROR = 'error'

    def __str__(self) -> str:
        return self.value


# ============================================
# Allowed state transitions
# ============================================

ALLOWED_TRANSITIONS: dict[VoiceChatState, Set[VoiceChatState]] = {
    VoiceChatState.IDLE: {
        VoiceChatState.CONNECTING,
    },
    VoiceChatState.CONNECTING: {
        VoiceChatState.CONNECTED,
        VoiceChatState.ERROR,
        VoiceChatState.IDLE,  # if cancelled mid-connect
    },
    VoiceChatState.CONNECTED: {
        VoiceChatState.RECONNECTING,
        VoiceChatState.DISCONNECTING,
        VoiceChatState.ERROR,
    },
    VoiceChatState.RECONNECTING: {
        VoiceChatState.CONNECTED,
        VoiceChatState.ERROR,
        VoiceChatState.DISCONNECTING,
        VoiceChatState.IDLE,  # give up
    },
    VoiceChatState.DISCONNECTING: {
        VoiceChatState.IDLE,
        VoiceChatState.ERROR,
    },
    VoiceChatState.ERROR: {
        VoiceChatState.IDLE,  # reset after error
        VoiceChatState.CONNECTING,  # retry from error
    },
}


def can_transition(from_state: VoiceChatState, to_state: VoiceChatState) -> bool:
    """Check if a state transition is allowed."""
    return to_state in ALLOWED_TRANSITIONS.get(from_state, set())


def is_active_state(state: VoiceChatState) -> bool:
    """Check if the state represents an active connection."""
    return state in (
        VoiceChatState.CONNECTED,
        VoiceChatState.CONNECTING,
        VoiceChatState.RECONNECTING,
    )


def is_terminal_state(state: VoiceChatState) -> bool:
    """Check if the state is terminal (no further activity)."""
    return state in (VoiceChatState.IDLE, VoiceChatState.ERROR)


# ============================================
# Persian labels for UI
# ============================================

STATE_LABELS_FA: dict[VoiceChatState, str] = {
    VoiceChatState.IDLE: '💤 غیرفعال',
    VoiceChatState.CONNECTING: '🔄 در حال اتصال...',
    VoiceChatState.CONNECTED: '✅ متصل',
    VoiceChatState.RECONNECTING: '🔁 در حال اتصال مجدد...',
    VoiceChatState.DISCONNECTING: '👋 در حال خروج...',
    VoiceChatState.ERROR: '❌ خطا',
}


def get_state_label(state: VoiceChatState) -> str:
    """Get a human-readable Persian label for a state."""
    return STATE_LABELS_FA.get(state, str(state))
