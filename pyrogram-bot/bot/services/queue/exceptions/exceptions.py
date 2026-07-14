"""
exceptions.py

Custom exceptions for the Queue system.

SOLID:
- Single Responsibility: each exception represents one failure mode
- Open/Closed: new exceptions can be added without modifying existing ones
"""


class QueueError(Exception):
    """Base exception for all queue errors."""

    def __init__(self, message: str, chat_id: int | None = None) -> None:
        super().__init__(message)
        self.chat_id = chat_id
        self.message = message


class QueueEmptyError(QueueError):
    """Raised when an operation requires items but the queue is empty."""

    def __init__(self, chat_id: int | None = None) -> None:
        super().__init__('صف خالی است', chat_id)


class QueueFullError(QueueError):
    """Raised when trying to add to a full queue."""

    def __init__(self, max_size: int) -> None:
        super().__init__(f'صف پر است (حداکثر {max_size} آیتم)')


class TrackNotFoundError(QueueError):
    """Raised when a track is not found in the queue."""

    def __init__(self, track_id: str) -> None:
        super().__init__(f'آهنگ با شناسه {track_id} در صف یافت نشد')


class QueueNotPlayingError(QueueError):
    """Raised when an operation requires active playback."""

    def __init__(self, chat_id: int | None = None) -> None:
        msg = 'هیچ آهنگی در حال پخش نیست'
        if chat_id:
            msg = f'در چت {chat_id} هیچ آهنگی در حال پخش نیست'
        super().__init__(msg, chat_id)


class QueueAlreadyPlayingError(QueueError):
    """Raised when trying to play while already playing."""

    def __init__(self, chat_id: int) -> None:
        super().__init__(f'در چت {chat_id} از قبل آهنگی در حال پخش است', chat_id)


class InvalidVolumeError(QueueError):
    """Raised when volume is out of range."""

    def __init__(self, volume: int) -> None:
        super().__init__(f'صددا باید بین 0 تا 200 باشد (دریافتی: {volume})')


class InvalidPositionError(QueueError):
    """Raised when a queue position is invalid."""

    def __init__(self, position: int, max_position: int) -> None:
        super().__init__(
            f'موقعیت {position} نامعتبر است (بازه مجاز: 1 تا {max_position})'
        )


class QueueNotInitializedError(QueueError):
    """Raised when the queue system hasn't been started."""

    def __init__(self) -> None:
        super().__init__('سیستم صف راه‌اندازی نشده است')


class DuplicateTrackError(QueueError):
    """Raised when trying to add a duplicate track (when duplicates are disabled)."""

    def __init__(self, source: str) -> None:
        super().__init__(f'این آهنگ قبلاً به صف اضافه شده: {source}')
