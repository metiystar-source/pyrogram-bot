"""
media_types.py

Media type definitions and supported formats.

SOLID:
- Single Responsibility: only defines media types and formats
- Open/Closed: new formats can be added to the SUPPORTED set
"""

import enum
from dataclasses import dataclass


class MediaType(str, enum.Enum):
    """Type of media (audio or video)."""

    AUDIO = 'audio'
    VIDEO = 'video'
    UNKNOWN = 'unknown'

    def __str__(self) -> str:
        return self.value


class MediaQuality(str, enum.Enum):
    """Quality presets for transcoding."""

    LOW = 'low'        # 64k audio, 360p video
    MEDIUM = 'medium'  # 128k audio, 480p video
    HIGH = 'high'      # 192k audio, 720p video
    ORIGINAL = 'original'  # No transcoding

    def __str__(self) -> str:
        return self.value


# ============================================
# Supported formats
# ============================================

SUPPORTED_AUDIO_FORMATS: frozenset[str] = frozenset({
    'mp3', 'wav', 'ogg', 'oga', 'm4a', 'aac', 'flac', 'opus', 'wma',
})

SUPPORTED_VIDEO_FORMATS: frozenset[str] = frozenset({
    'mp4', 'mkv', 'webm', 'avi', 'mov', 'flv', 'wmv', 'm4v',
})

SUPPORTED_FORMATS: frozenset[str] = SUPPORTED_AUDIO_FORMATS | SUPPORTED_VIDEO_FORMATS


def get_media_type(format_name: str) -> MediaType:
    """
    Determine the media type from a format extension.

    Args:
        format_name: File extension (without dot), e.g. 'mp3', 'mp4'

    Returns:
        MediaType.AUDIO, MediaType.VIDEO, or MediaType.UNKNOWN
    """
    fmt = format_name.lower().lstrip('.')

    if fmt in SUPPORTED_AUDIO_FORMATS:
        return MediaType.AUDIO

    if fmt in SUPPORTED_VIDEO_FORMATS:
        return MediaType.VIDEO

    return MediaType.UNKNOWN


def is_format_supported(format_name: str) -> bool:
    """Check if a format is supported."""
    return get_media_type(format_name) != MediaType.UNKNOWN


# ============================================
# FFmpeg quality presets
# ============================================

@dataclass(frozen=True)
class QualityPreset:
    """FFmpeg parameters for a specific quality level."""

    audio_bitrate: str        # e.g. '128k'
    audio_sample_rate: int    # e.g. 48000
    video_resolution: str | None  # e.g. '1280:720' or None for audio-only
    video_bitrate: str | None     # e.g. '1000k' or None
    video_fps: int | None         # e.g. 30 or None


QUALITY_PRESETS: dict[MediaQuality, QualityPreset] = {
    MediaQuality.LOW: QualityPreset(
        audio_bitrate='64k',
        audio_sample_rate=44100,
        video_resolution='640:360',
        video_bitrate='500k',
        video_fps=24,
    ),
    MediaQuality.MEDIUM: QualityPreset(
        audio_bitrate='128k',
        audio_sample_rate=48000,
        video_resolution='854:480',
        video_bitrate='1000k',
        video_fps=30,
    ),
    MediaQuality.HIGH: QualityPreset(
        audio_bitrate='192k',
        audio_sample_rate=48000,
        video_resolution='1280:720',
        video_bitrate='2500k',
        video_fps=30,
    ),
    MediaQuality.ORIGINAL: QualityPreset(
        audio_bitrate='192k',
        audio_sample_rate=48000,
        video_resolution=None,
        video_bitrate=None,
        video_fps=None,
    ),
}


def get_quality_preset(quality: MediaQuality) -> QualityPreset:
    """Get the FFmpeg preset for a quality level."""
    return QUALITY_PRESETS.get(quality, QUALITY_PRESETS[MediaQuality.MEDIUM])


# ============================================
# Limits
# ============================================

@dataclass(frozen=True)
class MediaLimits:
    """Limits for media files."""

    max_file_size_mb: float = 100.0       # 100 MB max
    max_duration_minutes: float = 60.0    # 60 minutes max
    max_concurrent_streams: int = 5       # Max simultaneous streams


DEFAULT_LIMITS = MediaLimits()
