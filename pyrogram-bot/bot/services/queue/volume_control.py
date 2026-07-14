"""
volume_control.py

Volume management for playback.

Features:
- Range: 0-200% (allowing boost above 100%)
- Default: 100%
- Smooth transitions (optional fade)
- Validation on set

SOLID:
- Single Responsibility: only manages volume value
"""

from bot.services.queue.exceptions import InvalidVolumeError
from bot.services.queue.types import DEFAULT_VOLUME, MAX_VOLUME, MIN_VOLUME


class VolumeControl:
    """
    Manages playback volume for a chat.

    Volume is stored as an integer 0-200:
    - 0   = muted
    - 100 = normal volume
    - 200 = double volume (boost, may cause distortion)

    The actual FFmpeg volume filter is applied as:
        -af "volume={volume/100}.0"
    """

    def __init__(self, initial_volume: int = DEFAULT_VOLUME) -> None:
        self._volume = self._validate(initial_volume)
        self._previous_volume: int | None = None  # for unmute

    @property
    def volume(self) -> int:
        """Current volume (0-200)."""
        return self._volume

    @property
    def is_muted(self) -> bool:
        return self._volume == 0

    @property
    def ffmpeg_filter(self) -> str:
        """
        Get the FFmpeg audio filter string for this volume.

        Returns a string like "volume=1.0" that can be passed to
        FFmpeg as -af.
        """
        return f'volume={self._volume / 100.0:.2f}'

    def set(self, volume: int) -> int:
        """
        Set the volume.

        Args:
            volume: Volume level (0-200)

        Returns:
            The new volume level

        Raises:
            InvalidVolumeError: if volume is out of range
        """
        self._volume = self._validate(volume)

        # Clear previous volume if we're no longer muted
        if self._volume > 0:
            self._previous_volume = None

        return self._volume

    def increase(self, amount: int = 10) -> int:
        """Increase volume by a given amount (capped at MAX_VOLUME)."""
        return self.set(min(self._volume + amount, MAX_VOLUME))

    def decrease(self, amount: int = 10) -> int:
        """Decrease volume by a given amount (floored at 0)."""
        return self.set(max(self._volume - amount, MIN_VOLUME))

    def mute(self) -> int:
        """Mute (set volume to 0, remembering the previous level)."""
        if self._volume > 0:
            self._previous_volume = self._volume
        self._volume = 0
        return self._volume

    def unmute(self) -> int:
        """Unmute (restore previous volume, or 100 if no previous)."""
        self._volume = self._previous_volume or DEFAULT_VOLUME
        self._previous_volume = None
        return self._volume

    def toggle_mute(self) -> int:
        """Toggle between muted and unmuted."""
        if self.is_muted:
            return self.unmute()
        return self.mute()

    @staticmethod
    def _validate(volume: int) -> int:
        """Validate that volume is in range."""
        if not isinstance(volume, int):
            raise InvalidVolumeError(int(volume) if volume else 0)
        if volume < MIN_VOLUME or volume > MAX_VOLUME:
            raise InvalidVolumeError(volume)
        return volume

    def to_dict(self) -> dict:
        return {
            'volume': self._volume,
            'is_muted': self.is_muted,
            'ffmpeg_filter': self.ffmpeg_filter,
        }

    def __repr__(self) -> str:
        return f'VolumeControl({self._volume}%)'
