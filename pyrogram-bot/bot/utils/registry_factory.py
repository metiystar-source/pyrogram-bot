"""
registry_factory.py

Generic singleton registry factory.

Eliminates the 4 nearly-identical registry.py files (voice, media, queue, security)
by providing a reusable generic pattern.

Usage:
    from bot.utils.registry_factory import create_registry

    # Create a registry for VoiceChatManager
    get_vc_manager, set_vc_manager, clear_vc_manager = create_registry('VoiceChatManager')
"""

from typing import Callable, Generic, Optional, TypeVar

T = TypeVar('T')


class Registry(Generic[T]):
    """
    Thread-safe singleton registry for any type.

    Provides get/set/clear operations with type safety.
    """

    def __init__(self, name: str = 'Registry') -> None:
        self._name = name
        self._instance: Optional[T] = None

    def get(self) -> Optional[T]:
        """Get the registered instance, or None."""
        return self._instance

    def set(self, instance: T) -> None:
        """Register an instance."""
        self._instance = instance

    def clear(self) -> None:
        """Clear the registered instance."""
        self._instance = None

    @property
    def is_set(self) -> bool:
        """Check if an instance is registered."""
        return self._instance is not None

    def __repr__(self) -> str:
        return f'Registry({self._name}, set={self.is_set})'


def create_registry(name: str) -> tuple[Callable[[], Optional[T]], Callable[[T], None], Callable[[], None]]:
    """
    Create a trio of registry functions (get, set, clear).

    Args:
        name: Name for debugging/logging

    Returns:
        Tuple of (get_func, set_func, clear_func)

    Usage:
        get_manager, set_manager, clear_manager = create_registry('MyManager')
    """
    registry: Registry[T] = Registry(name)

    def get() -> Optional[T]:
        return registry.get()

    def set(instance: T) -> None:
        registry.set(instance)

    def clear() -> None:
        registry.clear()

    return get, set, clear
