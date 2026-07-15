"""
types.py

Queue system type definitions and enums.

SOLID:
- Single Responsibility: only defines types and enums
"""

import enum


class LoopMode(str, enum.Enum):
    """
    Loop behavior for the queue.

    NONE  → play through the queue once, then stop
    ALL   → when the last track finishes, restart from the first
    SINGLE → repeat the current track indefinitely
    """

    NONE = 'none'
    ALL = 'all'
    SINGLE = 'single'

    def __str__(self) -> str:
        return self.value

    @property
    def label_fa(self) -> str:
        labels = {
            LoopMode.NONE: '🔁 خاموش',
            LoopMode.ALL: '🔁 همه آهنگ‌ها',
            LoopMode.SINGLE: '🔂 این آهنگ',
        }
        return labels.get(self, '🔁 خاموش')

    def next(self) -> 'LoopMode':
        """Cycle to the next loop mode: NONE → ALL → SINGLE → NONE."""
        order = [LoopMode.NONE, LoopMode.ALL, LoopMode.SINGLE]
        idx = order.index(self)
        return order[(idx + 1) % len(order)]


class QueueState(str, enum.Enum):
    """
    State of a per-chat queue.

    IDLE    → no tracks loaded / stopped
    PLAYING → a track is actively playing
    PAUSED  → playback is paused
    """

    IDLE = 'idle'
    PLAYING = 'playing'
    PAUSED = 'paused'

    def __str__(self) -> str:
        return self.value

    @property
    def label_fa(self) -> str:
        labels = {
            QueueState.IDLE: '💤 متوقف',
            QueueState.PLAYING: '▶️ در حال پخش',
            QueueState.PAUSED: '⏸️ متوقف موقت',
        }
        return labels.get(self, '💤 متوقف')


class ShuffleMode(str, enum.Enum):
    """
    Shuffle behavior.

    OFF → play in original order
    ON  → play in shuffled order
    """

    OFF = 'off'
    ON = 'on'

    def __str__(self) -> str:
        return self.value

    @property
    def label_fa(self) -> str:
        return '🔀 روشن' if self == ShuffleMode.ON else '🔀 خاموش'

    def toggle(self) -> 'ShuffleMode':
        return ShuffleMode.ON if self == ShuffleMode.OFF else ShuffleMode.OFF


# ============================================
# Constants
# ============================================

DEFAULT_MAX_QUEUE_SIZE = 100
DEFAULT_VOLUME = 100
MIN_VOLUME = 0
MAX_VOLUME = 200  # Allow boost above 100%
