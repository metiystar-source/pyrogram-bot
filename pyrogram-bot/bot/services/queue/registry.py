"""
registry.py

Global registry for the QueueManager singleton.
"""

from typing import Optional

from bot.services.queue.queue_manager import QueueManager


_manager: Optional[QueueManager] = None


def set_queue_manager(manager: QueueManager) -> None:
    """Register the queue manager. Call once at startup."""
    global _manager
    _manager = manager


def get_queue_manager() -> Optional[QueueManager]:
    """Get the registered queue manager, or None if not set."""
    return _manager


def clear_queue_manager() -> None:
    """Clear the registered manager. Call on shutdown."""
    global _manager
    _manager = None
