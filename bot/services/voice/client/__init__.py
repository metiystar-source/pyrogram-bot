"""Voice chat client implementations."""

from bot.services.voice.client.client_interface import IVoiceChatClient
from bot.services.voice.client.mock_client import MockVoiceChatClient
from bot.services.voice.client.factory import create_voice_chat_client

# PyTgCallsClient is only available if pytgcalls is installed
try:
    from bot.services.voice.client.pytgcalls_client import PyTgCallsClient
except Exception:
    PyTgCallsClient = None  # type: ignore

__all__ = [
    'IVoiceChatClient',
    'MockVoiceChatClient',
    'PyTgCallsClient',
    'create_voice_chat_client',
]
