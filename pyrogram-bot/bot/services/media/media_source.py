"""
media_source.py

Represents a media source (file path or URL) and its metadata.

MediaSource is the input to the player.
MediaInfo is the parsed metadata (duration, bitrate, etc.) from ffprobe.

SOLID:
- Single Responsibility: MediaSource identifies a source, MediaInfo describes it
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from bot.services.media.media_types import MediaType, get_media_type


@dataclass(frozen=True)
class MediaSource:
    """
    A media source to be played.

    Can be either:
    - A local file path
    - A URL (http/https)
    """

    path: str
    is_url: bool = False
    custom_title: Optional[str] = None

    @classmethod
    def from_file(cls, file_path: str, title: Optional[str] = None) -> 'MediaSource':
        """Create a MediaSource from a local file path."""
        return cls(path=file_path, is_url=False, custom_title=title)

    @classmethod
    def from_url(cls, url: str, title: Optional[str] = None) -> 'MediaSource':
        """Create a MediaSource from a URL."""
        return cls(path=url, is_url=True, custom_title=title)

    @classmethod
    def from_string(cls, source: str, title: Optional[str] = None) -> 'MediaSource':
        """Auto-detect if the source is a URL or file path."""
        parsed = urlparse(source)
        if parsed.scheme in ('http', 'https'):
            return cls.from_url(source, title)
        return cls.from_file(source, title)

    @property
    def extension(self) -> str:
        """Get the file extension (without dot, lowercase)."""
        path = self.path.split('?')[0]  # Remove query string for URLs
        return Path(path).suffix.lower().lstrip('.')

    @property
    def media_type(self) -> MediaType:
        """Determine if this is audio or video."""
        return get_media_type(self.extension)

    @property
    def is_supported(self) -> bool:
        """Check if the format is supported."""
        return self.media_type != MediaType.UNKNOWN

    @property
    def display_name(self) -> str:
        """Get a human-readable name for the source."""
        if self.custom_title:
            return self.custom_title

        if self.is_url:
            # Use the last part of the URL path
            path = self.path.split('?')[0].rstrip('/')
            return path.split('/')[-1] or self.path

        return os.path.basename(self.path)

    def __str__(self) -> str:
        return f'MediaSource({self.display_name})'


@dataclass
class MediaInfo:
    """
    Metadata about a media file, parsed via ffprobe.

    Includes duration, bitrate, codec, and stream information.
    """

    source: MediaSource
    duration_seconds: float
    size_bytes: int
    media_type: MediaType
    audio_codec: Optional[str] = None
    audio_bitrate: Optional[int] = None
    audio_sample_rate: Optional[int] = None
    video_codec: Optional[str] = None
    video_width: Optional[int] = None
    video_height: Optional[int] = None
    video_fps: Optional[float] = None
    video_bitrate: Optional[int] = None
    metadata: dict = field(default_factory=dict)

    @property
    def duration_formatted(self) -> str:
        """Format duration as MM:SS or HH:MM:SS."""
        total_seconds = int(self.duration_seconds)
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        if hours > 0:
            return f'{hours:02d}:{minutes:02d}:{seconds:02d}'
        return f'{minutes:02d}:{seconds:02d}'

    @property
    def size_mb(self) -> float:
        """File size in megabytes."""
        return self.size_bytes / (1024 * 1024)

    @property
    def resolution_label(self) -> Optional[str]:
        """Human-readable resolution (e.g. '720p')."""
        if not self.video_height:
            return None

        height = self.video_height
        # Standard labels
        if height >= 2160:
            return '4K'
        if height >= 1440:
            return '1440p'
        if height >= 1080:
            return '1080p'
        if height >= 720:
            return '720p'
        if height >= 480:
            return '480p'
        if height >= 360:
            return '360p'
        return f'{height}p'

    @property
    def is_audio_only(self) -> bool:
        """Check if this is audio-only (no video stream)."""
        return self.media_type == MediaType.AUDIO or self.video_codec is None

    def to_dict(self) -> dict:
        """Serialize to dictionary (for logging/status)."""
        return {
            'title': self.source.display_name,
            'duration_seconds': self.duration_seconds,
            'duration_formatted': self.duration_formatted,
            'size_mb': round(self.size_mb, 2),
            'media_type': self.media_type.value,
            'audio_codec': self.audio_codec,
            'audio_bitrate': self.audio_bitrate,
            'video_codec': self.video_codec,
            'resolution': self.resolution_label,
            'video_fps': self.video_fps,
        }
