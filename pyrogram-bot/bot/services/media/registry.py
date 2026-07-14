"""
registry.py

Global registry for the MediaPlayerManager singleton.

Allows handlers to access the manager without passing it through
every function call.
"""

from typing import Optional

from bot.services.media.manager import MediaPlayerManager


_manager: Optional[MediaPlayerManager] = None


def set_media_player_manager(manager: MediaPlayerManager) -> None:
    """Register the media player manager. Call once at startup."""
    global _manager
    _manager = manager


def get_media_player_manager() -> Optional[MediaPlayerManager]:
    """Get the registered media player manager, or None if not set."""
    return _manager


def clear_media_player_manager() -> None:
    """Clear the registered manager. Call on shutdown."""
    global _manager
    _manager = None
