"""
Voice chat system package.

Public API:
    VoiceChatManager — main orchestrator
    VoiceChatState — connection states
    VoiceChatEvent — event dataclass
    create_voice_chat_client — factory for client implementations
"""

from bot.services.voice.manager import VoiceChatManager, ChatConnectionInfo
from bot.services.voice.states import (
    VoiceChatState,
    can_transition,
    is_active_state,
    is_terminal_state,
    get_state_label,
)
from bot.services.voice.events import (
    VoiceChatEvent,
    VoiceChatEventType,
    VoiceChatEventEmitter,
    VoiceChatEventHandler,
)
from bot.services.voice.reconnection import (
    ReconnectionConfig,
    ReconnectionStrategy,
    ReconnectionAttempt,
)
from bot.services.voice.monitor import VoiceChatMonitor
from bot.services.voice.client import (
    IVoiceChatClient,
    MockVoiceChatClient,
    PyTgCallsClient,
    create_voice_chat_client,
)
from bot.services.voice.exceptions import (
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
    # Manager
    'VoiceChatManager',
    'ChatConnectionInfo',
    # States
    'VoiceChatState',
    'can_transition',
    'is_active_state',
    'is_terminal_state',
    'get_state_label',
    # Events
    'VoiceChatEvent',
    'VoiceChatEventType',
    'VoiceChatEventEmitter',
    'VoiceChatEventHandler',
    # Reconnection
    'ReconnectionConfig',
    'ReconnectionStrategy',
    'ReconnectionAttempt',
    # Monitor
    'VoiceChatMonitor',
    # Clients
    'IVoiceChatClient',
    'MockVoiceChatClient',
    'PyTgCallsClient',
    'create_voice_chat_client',
    # Exceptions
    'VoiceChatError',
    'VoiceChatNotConnectedError',
    'VoiceChatAlreadyConnectedError',
    'VoiceChatNotFoundError',
    'VoiceChatConnectionFailedError',
    'VoiceChatReconnectionFailedError',
    'VoiceChatClientNotInitializedError',
    'VoiceChatBlockedError',
]
