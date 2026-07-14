"""Media player exceptions."""

from bot.services.media.exceptions.exceptions import (
    MediaPlayerError,
    MediaNotFoundError,
    MediaNotSupportedError,
    MediaTooLargeError,
    MediaTooLongError,
    FFmpegNotAvailableError,
    FFmpegProcessError,
    MediaPlayerNotInitializedError,
    MediaPlayerAlreadyPlayingError,
    MediaPlayerNotPlayingError,
    InvalidSeekPositionError,
    ResourceLimitExceededError,
)

__all__ = [
    'MediaPlayerError',
    'MediaNotFoundError',
    'MediaNotSupportedError',
    'MediaTooLargeError',
    'MediaTooLongError',
    'FFmpegNotAvailableError',
    'FFmpegProcessError',
    'MediaPlayerNotInitializedError',
    'MediaPlayerAlreadyPlayingError',
    'MediaPlayerNotPlayingError',
    'InvalidSeekPositionError',
    'ResourceLimitExceededError',
]
