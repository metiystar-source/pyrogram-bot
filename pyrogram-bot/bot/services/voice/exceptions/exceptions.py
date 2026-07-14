"""
exceptions.py

Custom exceptions for the Voice Chat system.

Each exception represents a specific failure mode that the
VoiceChatManager can handle differently.

SOLID:
- Single Responsibility: each exception represents one failure mode
- Open/Closed: new exceptions can be added without modifying existing ones
"""


class VoiceChatError(Exception):
    """Base exception for all voice chat errors."""

    def __init__(self, message: str, chat_id: int | None = None) -> None:
        super().__init__(message)
        self.chat_id = chat_id
        self.message = message


class VoiceChatNotConnectedError(VoiceChatError):
    """Raised when an operation requires an active VC connection."""

    def __init__(self, chat_id: int | None = None) -> None:
        super().__init__(
            'ربات در هیچ voice chat متصل نیست' if chat_id is None
            else f'ربات در voice chat چت {chat_id} متصل نیست',
            chat_id
        )


class VoiceChatAlreadyConnectedError(VoiceChatError):
    """Raised when trying to join a VC that's already joined."""

    def __init__(self, chat_id: int) -> None:
        super().__init__(f'ربات از قبل در voice chat چت {chat_id} متصل است', chat_id)


class VoiceChatNotFoundError(VoiceChatError):
    """Raised when a voice chat doesn't exist in the chat."""

    def __init__(self, chat_id: int) -> None:
        super().__init__(
            f'در چت {chat_id} هیچ voice chat فعالی وجود ندارد. '
            f'ابتدا یک voice chat را در گروه شروع کنید.',
            chat_id
        )


class VoiceChatConnectionFailedError(VoiceChatError):
    """Raised when the connection attempt fails."""

    def __init__(self, chat_id: int, reason: str) -> None:
        super().__init__(
            f'اتصال به voice chat چت {chat_id} ناموفق بود: {reason}',
            chat_id
        )


class VoiceChatReconnectionFailedError(VoiceChatError):
    """Raised when reconnection attempts are exhausted."""

    def __init__(self, chat_id: int, attempts: int) -> None:
        super().__init__(
            f'تلاش مجدد برای اتصال به voice chat چت {chat_id} پس از {attempts} بار ناموفق بود',
            chat_id
        )


class VoiceChatClientNotInitializedError(VoiceChatError):
    """Raised when the voice chat client hasn't been initialized."""

    def __init__(self) -> None:
        super().__init__(
            'کلاینت voice chat مقداردهی نشده است. '
            'ابتدا آن را در سیستم ثبت کنید.'
        )


class VoiceChatBlockedError(VoiceChatError):
    """Raised when a non-admin user tries to use VC commands."""

    def __init__(self) -> None:
        super().__init__('دسترسی به voice chat فقط برای ادمین‌ها مجاز است')
