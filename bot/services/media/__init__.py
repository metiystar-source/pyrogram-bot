"""
Media player system package.

Public API:
    MediaPlayerManager — main orchestrator
    MediaSource — represents a media source (file or URL)
    MediaInfo — metadata about a media file
    MediaValidator — validates sources via ffprobe
"""

from bot.services.media.manager import MediaPlayerManager, PlaybackInfo
from bot.services.media.media_source import MediaSource, MediaInfo
from bot.services.media.media_types import (
    MediaType,
    MediaQuality,
    MediaLimits,
    DEFAULT_LIMITS,
    SUPPORTED_FORMATS,
    SUPPORTED_AUDIO_FORMATS,
    SUPPORTED_VIDEO_FORMATS,
    get_media_type,
    is_format_supported,
    get_quality_preset,
)
from bot.services.media.media_validator import MediaValidator
from bot.services.media.resource_manager import ResourceManager
from bot.services.media.states import (
    MediaPlayerState,
    can_transition,
    is_active_state,
    is_playback_state,
    get_state_label,
)
from bot.services.media.player import (
    IMediaPlayer,
    FFmpegPlayer,
    MockPlayer,
    FFmpegProcess,
    create_media_player,
    check_ffmpeg_available,
    ensure_ffmpeg_available,
)
from bot.services.media.exceptions import (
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
    # Manager
    'MediaPlayerManager',
    'PlaybackInfo',
    # Source
    'MediaSource',
    'MediaInfo',
    # Types
    'MediaType',
    'MediaQuality',
    'MediaLimits',
    'DEFAULT_LIMITS',
    'SUPPORTED_FORMATS',
    'SUPPORTED_AUDIO_FORMATS',
    'SUPPORTED_VIDEO_FORMATS',
    'get_media_type',
    'is_format_supported',
    'get_quality_preset',
    # Validator
    'MediaValidator',
    # Resource manager
    'ResourceManager',
    # States
    'MediaPlayerState',
    'can_transition',
    'is_active_state',
    'is_playback_state',
    'get_state_label',
    # Players
    'IMediaPlayer',
    'FFmpegPlayer',
    'MockPlayer',
    'FFmpegProcess',
    'create_media_player',
    'check_ffmpeg_available',
    'ensure_ffmpeg_available',
    # Exceptions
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
