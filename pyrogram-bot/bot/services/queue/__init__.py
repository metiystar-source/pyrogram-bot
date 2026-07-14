"""
Queue system package.

Public API:
    QueueManager — main orchestrator
    MediaQueue — per-chat queue
    QueueEntry — a single track in the queue
    LoopMode, ShuffleMode, QueueState — enums
    VolumeControl — volume management
    ShuffleEngine — Fisher-Yates shuffle
"""

from bot.services.queue.queue_manager import QueueManager
from bot.services.queue.media_queue import MediaQueue
from bot.services.queue.queue_entry import QueueEntry
from bot.services.queue.types import (
    LoopMode,
    QueueState,
    ShuffleMode,
    DEFAULT_MAX_QUEUE_SIZE,
    DEFAULT_VOLUME,
    MIN_VOLUME,
    MAX_VOLUME,
)
from bot.services.queue.volume_control import VolumeControl
from bot.services.queue.shuffle_engine import ShuffleEngine
from bot.services.queue.exceptions import (
    QueueError,
    QueueEmptyError,
    QueueFullError,
    TrackNotFoundError,
    QueueNotPlayingError,
    QueueAlreadyPlayingError,
    InvalidVolumeError,
    InvalidPositionError,
    QueueNotInitializedError,
    DuplicateTrackError,
)

__all__ = [
    # Manager
    'QueueManager',
    # Queue
    'MediaQueue',
    'QueueEntry',
    # Types
    'LoopMode',
    'QueueState',
    'ShuffleMode',
    'DEFAULT_MAX_QUEUE_SIZE',
    'DEFAULT_VOLUME',
    'MIN_VOLUME',
    'MAX_VOLUME',
    # Components
    'VolumeControl',
    'ShuffleEngine',
    # Exceptions
    'QueueError',
    'QueueEmptyError',
    'QueueFullError',
    'TrackNotFoundError',
    'QueueNotPlayingError',
    'QueueAlreadyPlayingError',
    'InvalidVolumeError',
    'InvalidPositionError',
    'QueueNotInitializedError',
    'DuplicateTrackError',
]
