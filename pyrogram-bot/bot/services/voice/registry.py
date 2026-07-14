"""
registry.py

Global registry for the VoiceChatManager singleton.

The manager is created and started once at bot startup,
then accessed via get_voice_chat_manager() from anywhere
(handlers, middleware, etc.).

This avoids passing the manager through every function call.

SOLID:
- Single Responsibility: only holds the singleton reference
"""

from typing import Optional

from bot.services.voice.manager import VoiceChatManager


# Global singleton
_manager: Optional[VoiceChatManager] = None


def set_voice_chat_manager(manager: VoiceChatManager) -> None:
    """Register the voice chat manager. Call once at startup."""
    global _manager
    _manager = manager


def get_voice_chat_manager() -> Optional[VoiceChatManager]:
    """Get the registered voice chat manager, or None if not set."""
    return _manager


def clear_voice_chat_manager() -> None:
    """Clear the registered manager. Call on shutdown."""
    global _manager
    _manager = None
