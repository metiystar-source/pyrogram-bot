"""
media_validator.py

Validates media sources using ffprobe.

Responsibilities:
- Check if FFmpeg/ffprobe is available
- Verify the source exists (file or URL)
- Extract metadata (duration, size, codec)
- Enforce limits (size, duration, format)
- Reject unsupported formats

SOLID:
- Single Responsibility: only validates and extracts metadata
"""

import asyncio
import json
import os
from typing import Optional

from bot.core.logger import logger
from bot.services.media.exceptions import (
    MediaNotFoundError,
    MediaNotSupportedError,
    MediaTooLargeError,
    MediaTooLongError,
)
from bot.services.media.media_source import MediaInfo, MediaSource
from bot.services.media.media_types import MediaType, MediaLimits, DEFAULT_LIMITS
from bot.services.media.player.ffmpeg_process import FFPROBE_BINARY


class MediaValidator:
    """Validates media sources and extracts metadata via ffprobe."""

    def __init__(self, limits: Optional[MediaLimits] = None) -> None:
        self._limits = limits or DEFAULT_LIMITS

    @property
    def limits(self) -> MediaLimits:
        return self._limits

    async def validate(self, source: MediaSource) -> MediaInfo:
        """
        Validate a media source and extract its metadata.

        Args:
            source: The MediaSource to validate

        Returns:
            MediaInfo with parsed metadata

        Raises:
            MediaNotFoundError: if the source doesn't exist
            MediaNotSupportedError: if the format is not supported
            MediaTooLargeError: if the file is too big
            MediaTooLongError: if the duration is too long
        """
        # 1. Check format support
        if not source.is_supported:
            raise MediaNotSupportedError(source.extension or 'unknown')

        # 2. Check if source exists
        await self._check_source_exists(source)

        # 3. Get file size
        size_bytes = await self._get_size(source)

        # 4. Check size limit
        size_mb = size_bytes / (1024 * 1024)
        if size_mb > self._limits.max_file_size_mb:
            raise MediaTooLargeError(size_mb, self._limits.max_file_size_mb)

        # 5. Probe with ffprobe
        info = await self._probe(source, size_bytes)

        # 6. Check duration limit
        duration_min = info.duration_seconds / 60.0
        if duration_min > self._limits.max_duration_minutes:
            raise MediaTooLongError(duration_min, self._limits.max_duration_minutes)

        logger.info(
            'Media validated',
            title=info.source.display_name,
            duration=info.duration_formatted,
            size_mb=round(info.size_mb, 2),
            type=info.media_type.value,
        )

        return info

    async def _check_source_exists(self, source: MediaSource) -> None:
        """Check if the source exists."""
        if source.is_url:
            # For URLs, we can't check existence without downloading
            # ffprobe will fail later if the URL is invalid
            return

        if not os.path.exists(source.path):
            raise MediaNotFoundError(source.path)

    async def _get_size(self, source: MediaSource) -> int:
        """Get the file size in bytes."""
        if source.is_url:
            # For URLs, return 0 — size will be checked via ffprobe
            return 0

        try:
            return os.path.getsize(source.path)
        except OSError:
            return 0

    async def _probe(self, source: MediaSource, size_bytes: int) -> MediaInfo:
        """Run ffprobe to extract metadata."""
        # Build ffprobe command
        # -show_format: container metadata
        # -show_streams: individual stream metadata
        # -print_format json: machine-readable output
        cmd = [
            FFPROBE_BINARY,
            '-v', 'quiet',  # Suppress logs
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            source.path,
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError as e:
            raise MediaNotFoundError(f'ffprobe not found: {e}') from e

        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            error_msg = stderr.decode('utf-8', errors='replace')
            raise MediaNotFoundError(
                f'ffprobe failed for {source.display_name}: {error_msg}'
            )

        # Parse JSON output
        try:
            data = json.loads(stdout.decode('utf-8'))
        except json.JSONDecodeError as e:
            raise MediaNotFoundError(f'Invalid ffprobe output: {e}') from e

        return self._parse_probe_output(data, source, size_bytes)

    def _parse_probe_output(
        self,
        data: dict,
        source: MediaSource,
        size_bytes: int,
    ) -> MediaInfo:
        """Parse ffprobe JSON output into MediaInfo."""

        # Format-level info
        format_data = data.get('format', {})
        duration_str = format_data.get('duration', '0')
        try:
            duration = float(duration_str)
        except (ValueError, TypeError):
            duration = 0.0

        # If size wasn't available from OS, use ffprobe's value
        if size_bytes == 0:
            size_str = format_data.get('size', '0')
            try:
                size_bytes = int(size_str)
            except (ValueError, TypeError):
                size_bytes = 0

        # Stream-level info
        streams = data.get('streams', [])

        audio_codec = None
        audio_bitrate = None
        audio_sample_rate = None
        video_codec = None
        video_width = None
        video_height = None
        video_fps = None
        video_bitrate = None

        for stream in streams:
            codec_type = stream.get('codec_type', '')

            if codec_type == 'audio' and audio_codec is None:
                audio_codec = stream.get('codec_name')
                audio_bitrate = self._safe_int(stream.get('bit_rate'))
                audio_sample_rate = self._safe_int(stream.get('sample_rate'))

            elif codec_type == 'video' and video_codec is None:
                video_codec = stream.get('codec_name')
                video_width = self._safe_int(stream.get('width'))
                video_height = self._safe_int(stream.get('height'))
                video_bitrate = self._safe_int(stream.get('bit_rate'))

                # Parse FPS (can be avg_frame_rate or r_frame_rate)
                fps_str = stream.get('avg_frame_rate', '0/1')
                video_fps = self._parse_fraction(fps_str)

        # Determine media type
        if video_codec is not None:
            media_type = MediaType.VIDEO
        elif audio_codec is not None:
            media_type = MediaType.AUDIO
        else:
            media_type = source.media_type

        # Extract additional metadata
        tags = format_data.get('tags', {})
        metadata = {
            'title': tags.get('title'),
            'artist': tags.get('artist'),
            'album': tags.get('album'),
            'format': format_data.get('format_name'),
        }

        return MediaInfo(
            source=source,
            duration_seconds=duration,
            size_bytes=size_bytes,
            media_type=media_type,
            audio_codec=audio_codec,
            audio_bitrate=audio_bitrate,
            audio_sample_rate=audio_sample_rate,
            video_codec=video_codec,
            video_width=video_width,
            video_height=video_height,
            video_fps=video_fps,
            video_bitrate=video_bitrate,
            metadata=metadata,
        )

    @staticmethod
    def _safe_int(value) -> Optional[int]:
        """Safely convert to int."""
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _parse_fraction(frac_str: str) -> Optional[float]:
        """Parse a fraction string like '30000/1001' to a float."""
        try:
            if '/' in frac_str:
                num, den = frac_str.split('/')
                num = float(num)
                den = float(den)
                return num / den if den != 0 else None
            return float(frac_str)
        except (ValueError, TypeError):
            return None
