"""
exceptions.py

Custom exceptions for the Media Player system.

Each exception represents a specific failure mode so that
handlers and the manager can react appropriately.

SOLID:
- Single Responsibility: each exception represents one failure mode
- Open/Closed: new exceptions can be added without modifying existing ones
"""


class MediaPlayerError(Exception):
    """Base exception for all media player errors."""

    def __init__(self, message: str, chat_id: int | None = None) -> None:
        super().__init__(message)
        self.chat_id = chat_id
        self.message = message


class MediaNotFoundError(MediaPlayerError):
    """Raised when a media source cannot be found."""

    def __init__(self, source: str) -> None:
        super().__init__(f'فایل رسانه یافت نشد: {source}')


class MediaNotSupportedError(MediaPlayerError):
    """Raised when a media format is not supported."""

    def __init__(self, format_name: str) -> None:
        super().__init__(
            f'فرمت رسانه پشتیبانی نمی‌شود: {format_name}. '
            f'فرمت‌های مجاز: mp3, wav, ogg, m4a, mp4, mkv, webm'
        )


class MediaTooLargeError(MediaPlayerError):
    """Raised when a media file exceeds the size limit."""

    def __init__(self, size_mb: float, max_mb: float) -> None:
        super().__init__(
            f'حجم فایل ({size_mb:.1f} مگابایت) بیش از حد مجاز ({max_mb:.0f} مگابایت) است'
        )


class MediaTooLongError(MediaPlayerError):
    """Raised when a media file exceeds the duration limit."""

    def __init__(self, duration_min: float, max_min: float) -> None:
        super().__init__(
            f'مدت فایل ({duration_min:.0f} دقیقه) بیش از حد مجاز ({max_min:.0f} دقیقه) است'
        )


class FFmpegNotAvailableError(MediaPlayerError):
    """Raised when FFmpeg binary is not found on the system."""

    def __init__(self) -> None:
        super().__init__(
            'FFmpeg روی سیستم نصب نیست. لطفاً FFmpeg را نصب کنید: apt install ffmpeg'
        )


class FFmpegProcessError(MediaPlayerError):
    """Raised when the FFmpeg process fails."""

    def __init__(self, reason: str, return_code: int | None = None) -> None:
        super().__init__(f'خطای FFmpeg: {reason}')
        self.return_code = return_code


class MediaPlayerNotInitializedError(MediaPlayerError):
    """Raised when the player hasn't been started."""

    def __init__(self) -> None:
        super().__init__('سیستم پخش رسانه راه‌اندازی نشده است')


class MediaPlayerAlreadyPlayingError(MediaPlayerError):
    """Raised when trying to play while already playing."""

    def __init__(self, chat_id: int) -> None:
        super().__init__(f'در حال حاضر در چت {chat_id} رسانه‌ای در حال پخش است', chat_id)


class MediaPlayerNotPlayingError(MediaPlayerError):
    """Raised when an operation requires active playback."""

    def __init__(self, chat_id: int | None = None) -> None:
        msg = 'هیچ رسانه‌ای در حال پخش نیست'
        if chat_id:
            msg = f'در چت {chat_id} هیچ رسانه‌ای در حال پخش نیست'
        super().__init__(msg, chat_id)


class InvalidSeekPositionError(MediaPlayerError):
    """Raised when seeking to an invalid position."""

    def __init__(self, position: float, duration: float) -> None:
        super().__init__(
            f'موقعیت {position:.0f} ثانیه نامعتبر است (مدت فایل: {duration:.0f} ثانیه)'
        )


class ResourceLimitExceededError(MediaPlayerError):
    """Raised when too many concurrent streams are active."""

    def __init__(self, current: int, max_allowed: int) -> None:
        super().__init__(
            f'تعداد پخش همزمان ({current}) از حداکثر مجاز ({max_allowed}) بیشتر است'
        )
