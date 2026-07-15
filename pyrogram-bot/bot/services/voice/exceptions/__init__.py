"""Voice chat exceptions."""

from bot.services.voice.exceptions.exceptions import (
    VoiceChatError,
    VoiceChatNotConnectedError,
    VoiceChatAlreadyConnectedError,
    VoiceChatNotFoundError,
    VoiceChatConnectionFailedError,
    VoiceChatReconnectionFailedError,
    VoiceChatClientNotInitializedError,
    VoiceChatBlockedError,
)

__all__ = [
    'VoiceChatError',
    'VoiceChatNotConnectedError',
    'VoiceChatAlreadyConnectedError',
    'VoiceChatNotFoundError',
    'VoiceChatConnectionFailedError',
    'VoiceChatReconnectionFailedError',
    'VoiceChatClientNotInitializedError',
    'VoiceChatBlockedError',
]
