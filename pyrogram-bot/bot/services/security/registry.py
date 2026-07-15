"""
registry.py

Global registry for the SecurityManager singleton.
"""

from typing import Optional

from bot.services.security.security_manager import SecurityManager


_manager: Optional[SecurityManager] = None


def set_security_manager(manager: SecurityManager) -> None:
    """Register the security manager. Call once at startup."""
    global _manager
    _manager = manager


def get_security_manager() -> Optional[SecurityManager]:
    """Get the registered security manager, or None if not set."""
    return _manager


def clear_security_manager() -> None:
    """Clear the registered manager. Call on shutdown."""
    global _manager
    _manager = None
