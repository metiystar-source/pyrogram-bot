"""Queue exceptions."""

from bot.services.queue.exceptions.exceptions import (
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
