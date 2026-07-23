"""
shuffle_engine.py

Fisher-Yates shuffle implementation for queue reordering.

Features:
- Deterministic with optional seed (for reproducible shuffles)
- Preserves the original order (works on a copy)
- Can shuffle only the upcoming tracks (not the current one)
- Can restore original order

SOLID:
- Single Responsibility: only shuffles indices
"""

import random
from typing import List, Optional


class ShuffleEngine:
    """
    Fisher-Yates shuffle engine for the queue.

    The engine maintains a "shuffled order" — a mapping from
    logical position to original index. This allows:
    - Shuffling without modifying the original list
    - Restoring original order
    - Adding new items (they get appended to the shuffle)
    """

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)
        self._shuffle_order: List[int] = []
        self._is_shuffled = False

    @property
    def is_shuffled(self) -> bool:
        return self._is_shuffled

    @property
    def order(self) -> List[int]:
        """Get the current playback order (list of original indices)."""
        return list(self._shuffle_order)

    def set_items(self, count: int) -> None:
        """
        Initialize the shuffle order for `count` items.

        If not shuffled, the order is [0, 1, 2, ..., count-1].
        If shuffled, a random permutation is generated.
        """
        self._shuffle_order = list(range(count))

        if self._is_shuffled:
            self._shuffle()

    def add_item(self) -> None:
        """Add a new item (appended at the end of the original list)."""
        new_index = len(self._shuffle_order)
        self._shuffle_order.append(new_index)

        # If shuffled, randomly insert the new item somewhere
        # (but not before the current position)
        if self._is_shuffled and len(self._shuffle_order) > 1:
            # Move the new item to a random position in the latter half
            pos = self._rng.randint(len(self._shuffle_order) // 2, len(self._shuffle_order) - 1)
            item = self._shuffle_order.pop()
            self._shuffle_order.insert(pos, item)

    def remove_item(self, original_index: int) -> None:
        """
        Remove an item by its original index.

        Adjusts the shuffle order to account for the removed index.
        """
        # Remove from the order
        self._shuffle_order = [
            (i if i < original_index else i - 1)
            for i in self._shuffle_order
            if i != original_index
        ]

    def shuffle(self, preserve_current: int = 0) -> None:
        """
        Shuffle the order.

        Args:
            preserve_current: The current playback position (logical index).
                             Items before this position are kept in order.
                             Items from this position onwards are shuffled.
        """
        self._is_shuffled = True

        if preserve_current >= len(self._shuffle_order):
            return

        # Keep items before preserve_current in place, shuffle the rest
        head = self._shuffle_order[:preserve_current]
        tail = self._shuffle_order[preserve_current:]

        self._rng.shuffle(tail)
        self._shuffle_order = head + tail

    def unshuffle(self) -> None:
        """Restore original order."""
        self._is_shuffled = False
        self._shuffle_order.sort()

    def toggle(self, preserve_current: int = 0) -> bool:
        """
        Toggle shuffle on/off.

        Returns:
            New shuffle state (True = shuffled)
        """
        if self._is_shuffled:
            self.unshuffle()
        else:
            self.shuffle(preserve_current)
        return self._is_shuffled

    def get_original_index(self, logical_position: int) -> int:
        """
        Get the original list index for a logical position.

        Example: if shuffle_order is [2, 0, 1],
        then logical position 0 → original index 2.
        """
        if logical_position < 0 or logical_position >= len(self._shuffle_order):
            return logical_position
        return self._shuffle_order[logical_position]

    def get_logical_position(self, original_index: int) -> int:
        """
        Get the logical position for an original index.

        Inverse of get_original_index.
        """
        try:
            return self._shuffle_order.index(original_index)
        except ValueError:
            return -1

    def reset(self) -> None:
        """Reset the engine to initial state."""
        self._shuffle_order = []
        self._is_shuffled = False

    def _shuffle(self) -> None:
        """Internal Fisher-Yates shuffle."""
        self._rng.shuffle(self._shuffle_order)
