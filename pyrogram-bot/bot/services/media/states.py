"""
states.py

Media player state machine.

States:
  IDLE        → no media loaded
  LOADING     → media is being validated/prepared
  PLAYING     → FFmpeg is actively transcoding and streaming
  PAUSED      → playback is paused
  STOPPING    → stop in progress (FFmpeg terminating)
  ERROR       → unrecoverable error

Transitions:
  IDLE → LOADING → PLAYING
  PLAYING → PAUSED → PLAYING (resume)
  PLAYING → STOPPING → IDLE
  PAUSED → STOPPING → IDLE
  Any → ERROR

SOLID:
- Single Responsibility: only defines states and transitions
"""

import enum
from typing import Set


class MediaPlayerState(str, enum.Enum):
    """Media player states."""

    IDLE = 'idle'
    LOADING = 'loading'
    PLAYING = 'playing'
    PAUSED = 'paused'
    STOPPING = 'stopping'
    ERROR = 'error'

    def __str__(self) -> str:
        return self.value


# ============================================
# Allowed state transitions
# ============================================

ALLOWED_TRANSITIONS: dict[MediaPlayerState, Set[MediaPlayerState]] = {
    MediaPlayerState.IDLE: {
        MediaPlayerState.LOADING,
    },
    MediaPlayerState.LOADING: {
        MediaPlayerState.PLAYING,
        MediaPlayerState.ERROR,
        MediaPlayerState.IDLE,  # if loading fails
    },
    MediaPlayerState.PLAYING: {
        MediaPlayerState.PAUSED,
        MediaPlayerState.STOPPING,
        MediaPlayerState.ERROR,
        MediaPlayerState.IDLE,  # playback finished naturally
    },
    MediaPlayerState.PAUSED: {
        MediaPlayerState.PLAYING,  # resume
        MediaPlayerState.STOPPING,
        MediaPlayerState.ERROR,
    },
    MediaPlayerState.STOPPING: {
        MediaPlayerState.IDLE,
        MediaPlayerState.ERROR,
    },
    MediaPlayerState.ERROR: {
        MediaPlayerState.IDLE,  # reset
        MediaPlayerState.LOADING,  # retry with new media
    },
}


def can_transition(from_state: MediaPlayerState, to_state: MediaPlayerState) -> bool:
    """Check if a state transition is allowed."""
    return to_state in ALLOWED_TRANSITIONS.get(from_state, set())


def is_active_state(state: MediaPlayerState) -> bool:
    """Check if the state represents active playback."""
    return state in (
        MediaPlayerState.PLAYING,
        MediaPlayerState.LOADING,
    )


def is_playback_state(state: MediaPlayerState) -> bool:
    """Check if media is loaded (playing or paused)."""
    return state in (MediaPlayerState.PLAYING, MediaPlayerState.PAUSED)


# ============================================
# Persian labels for UI
# ============================================

STATE_LABELS_FA: dict[MediaPlayerState, str] = {
    MediaPlayerState.IDLE: '💤 هیچ رسانه‌ای پخش نمی‌شود',
    MediaPlayerState.LOADING: '🔄 در حال بارگذاری...',
    MediaPlayerState.PLAYING: '▶️ در حال پخش',
    MediaPlayerState.PAUSED: '⏸️ متوقف موقت',
    MediaPlayerState.STOPPING: '⏹️ در حال توقف...',
    MediaPlayerState.ERROR: '❌ خطا',
}


def get_state_label(state: MediaPlayerState) -> str:
    """Get a human-readable Persian label for a state."""
    return STATE_LABELS_FA.get(state, str(state))
