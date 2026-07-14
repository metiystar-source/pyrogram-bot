"""
media_queue.py

Per-chat media queue.

Manages:
- List of tracks (QueueEntry)
- Current playback position
- Loop mode (NONE, ALL, SINGLE)
- Shuffle (on/off, with ShuffleEngine)
- Volume (VolumeControl)

Operations:
- add(entry)         → add to end of queue
- add_next(entry)    → insert after current track
- remove(index)      → remove by position
- clear()            → remove all tracks
- get_current()      → current track
- get_next()         → advance to next (respecting loop/shuffle)
- get_previous()     → go back one track
- skip()             → same as get_next()
- jump_to(index)     → jump to a specific position
- get_tracks()       → list all tracks (in playback order)
- get_upcoming()     → tracks after current
- get_history()      → tracks before current (already played)

SOLID:
- Single Responsibility: manages one chat's queue
"""

from typing import List, Optional

from bot.core.logger import logger
from bot.services.queue.exceptions import (
    InvalidPositionError,
    QueueEmptyError,
    TrackNotFoundError,
)
from bot.services.queue.queue_entry import QueueEntry
from bot.services.queue.shuffle_engine import ShuffleEngine
from bot.services.queue.types import (
    DEFAULT_MAX_QUEUE_SIZE,
    DEFAULT_VOLUME,
    LoopMode,
    QueueState,
    ShuffleMode,
)
from bot.services.queue.volume_control import VolumeControl


class MediaQueue:
    """
    A media playback queue for a single chat.

    The queue maintains an ordered list of QueueEntry objects.
    The "current position" tracks which entry is playing.

    Shuffle is implemented via ShuffleEngine, which maintains a
    mapping from logical position → original index. When shuffle
    is on, get_next() follows the shuffled order.
    """

    def __init__(
        self,
        chat_id: int,
        max_size: int = DEFAULT_MAX_QUEUE_SIZE,
    ) -> None:
        self.chat_id = chat_id
        self._max_size = max_size

        # The actual list of entries (original insertion order)
        self._entries: List[QueueEntry] = []

        # Current logical position (0-indexed)
        # -1 means "not started" (before the first track)
        self._current_position: int = -1

        # State
        self._state: QueueState = QueueState.IDLE

        # Modes
        self._loop_mode: LoopMode = LoopMode.NONE
        self._shuffle_engine = ShuffleEngine()

        # Volume
        self._volume = VolumeControl(DEFAULT_VOLUME)

    # ========================================
    # Properties
    # ========================================

    @property
    def chat_id(self) -> int:
        return self._chat_id

    @chat_id.setter
    def chat_id(self, value: int) -> None:
        self._chat_id = value

    @property
    def state(self) -> QueueState:
        return self._state

    @property
    def loop_mode(self) -> LoopMode:
        return self._loop_mode

    @property
    def shuffle_mode(self) -> ShuffleMode:
        return ShuffleMode.ON if self._shuffle_engine.is_shuffled else ShuffleMode.OFF

    @property
    def volume(self) -> VolumeControl:
        return self._volume

    @property
    def is_empty(self) -> bool:
        return len(self._entries) == 0

    @property
    def size(self) -> int:
        return len(self._entries)

    @property
    def current_position(self) -> int:
        return self._current_position

    @property
    def is_shuffled(self) -> bool:
        return self._shuffle_engine.is_shuffled

    @property
    def max_size(self) -> int:
        return self._max_size

    # ========================================
    # State management
    # ========================================

    def set_state(self, state: QueueState) -> None:
        self._state = state

    # ========================================
    # Add / Remove
    # ========================================

    def add(self, entry: QueueEntry) -> int:
        """
        Add an entry to the end of the queue.

        Returns:
            The position (1-indexed) of the added entry
        """
        if len(self._entries) >= self._max_size:
            from bot.services.queue.exceptions import QueueFullError
            raise QueueFullError(self._max_size)

        self._entries.append(entry)
        self._shuffle_engine.add_item()

        position = len(self._entries)
        logger.debug(
            'Track added to queue',
            chat_id=self._chat_id,
            title=entry.display_title,
            position=position,
            total=len(self._entries),
        )

        return position

    def add_next(self, entry: QueueEntry) -> int:
        """
        Insert an entry right after the current track.

        If nothing is playing, adds to the end.
        """
        if len(self._entries) >= self._max_size:
            from bot.services.queue.exceptions import QueueFullError
            raise QueueFullError(self._max_size)

        # If not playing (position = -1), add to the end
        if self._current_position < 0:
            return self.add(entry)

        # Insert after current position
        insert_at = self._current_position + 1
        if insert_at >= len(self._entries):
            return self.add(entry)

        self._entries.insert(insert_at, entry)

        # Rebuild shuffle order (simplest approach for correctness)
        self._shuffle_engine.set_items(len(self._entries))
        if self._shuffle_engine.is_shuffled:
            self._shuffle_engine.shuffle(preserve_current=self._current_position + 1)

        return insert_at + 1  # 1-indexed

    def remove(self, position: int) -> QueueEntry:
        """
        Remove an entry by its 1-indexed position.

        Returns:
            The removed entry
        """
        self._validate_position(position)

        index = position - 1
        entry = self._entries.pop(index)

        # Adjust current position if needed
        if index < self._current_position:
            self._current_position -= 1
        elif index == self._current_position:
            # Removing the current track — position stays (will point to next)
            if self._current_position >= len(self._entries):
                self._current_position = len(self._entries) - 1

        # Rebuild shuffle order
        self._shuffle_engine.set_items(len(self._entries))
        if self._shuffle_engine.is_shuffled:
            self._shuffle_engine.shuffle(preserve_current=max(0, self._current_position))

        logger.debug(
            'Track removed from queue',
            chat_id=self._chat_id,
            title=entry.display_title,
            position=position,
        )

        return entry

    def remove_by_id(self, entry_id: str) -> Optional[QueueEntry]:
        """Remove an entry by its unique ID."""
        for i, entry in enumerate(self._entries):
            if entry.id == entry_id:
                return self.remove(i + 1)
        return None

    def clear(self) -> int:
        """
        Remove all entries.

        Returns:
            Number of entries removed
        """
        count = len(self._entries)
        self._entries.clear()
        self._shuffle_engine.reset()
        self._current_position = -1
        self._state = QueueState.IDLE
        return count

    # ========================================
    # Navigation
    # ========================================

    def get_current(self) -> Optional[QueueEntry]:
        """Get the current track, or None if not playing."""
        if self._current_position < 0 or self._current_position >= len(self._entries):
            return None
        return self._entries[self._current_position]

    def get_next(self) -> Optional[QueueEntry]:
        """
        Advance to the next track and return it.

        Respects loop mode:
        - SINGLE: returns the same track
        - ALL: wraps around to the beginning
        - NONE: stops at the end

        Returns:
            The next track, or None if the queue is exhausted
        """
        if self.is_empty:
            return None

        # SINGLE loop: return the same track
        if self._loop_mode == LoopMode.SINGLE:
            current = self.get_current()
            if current:
                return current
            # No current track — start from the beginning
            self._current_position = 0
            return self._entries[0]

        # Advance position
        self._current_position += 1

        # Wrap around for ALL loop
        if self._current_position >= len(self._entries):
            if self._loop_mode == LoopMode.ALL:
                self._current_position = 0
            else:
                # Queue exhausted
                self._current_position = len(self._entries) - 1
                return None

        return self._entries[self._current_position]

    def get_previous(self) -> Optional[QueueEntry]:
        """
        Go back to the previous track.

        Returns:
            The previous track, or None if at the beginning (with no loop)
        """
        if self.is_empty:
            return None

        self._current_position -= 1

        if self._current_position < 0:
            if self._loop_mode == LoopMode.ALL:
                self._current_position = len(self._entries) - 1
            else:
                self._current_position = 0
                return None

        return self._entries[self._current_position]

    def skip(self) -> Optional[QueueEntry]:
        """Alias for get_next()."""
        return self.get_next()

    def jump_to(self, position: int) -> QueueEntry:
        """
        Jump to a specific position (1-indexed).

        Returns:
            The entry at that position
        """
        self._validate_position(position)
        self._current_position = position - 1
        return self._entries[self._current_position]

    def start_from_beginning(self) -> Optional[QueueEntry]:
        """Reset to the first track."""
        if self.is_empty:
            return None
        self._current_position = 0
        return self._entries[0]

    # ========================================
    # Loop / Shuffle
    # ========================================

    def set_loop_mode(self, mode: LoopMode) -> LoopMode:
        """Set the loop mode."""
        self._loop_mode = mode
        logger.debug('Loop mode set', chat_id=self._chat_id, mode=mode.value)
        return self._loop_mode

    def cycle_loop_mode(self) -> LoopMode:
        """Cycle to the next loop mode: NONE → ALL → SINGLE → NONE."""
        self._loop_mode = self._loop_mode.next()
        return self._loop_mode

    def set_shuffle(self, mode: ShuffleMode) -> ShuffleMode:
        """Set shuffle on or off."""
        if mode == ShuffleMode.ON and not self._shuffle_engine.is_shuffled:
            self._shuffle_engine.set_items(len(self._entries))
            self._shuffle_engine.shuffle(preserve_current=max(0, self._current_position))
        elif mode == ShuffleMode.OFF and self._shuffle_engine.is_shuffled:
            self._shuffle_engine.unshuffle()

        logger.debug('Shuffle set', chat_id=self._chat_id, mode=mode.value)
        return self.shuffle_mode

    def toggle_shuffle(self) -> ShuffleMode:
        """Toggle shuffle on/off."""
        self._shuffle_engine.toggle(preserve_current=max(0, self._current_position))
        return self.shuffle_mode

    # ========================================
    # Listing
    # ========================================

    def get_tracks(self) -> List[QueueEntry]:
        """Get all tracks in playback order."""
        return list(self._entries)

    def get_upcoming(self, limit: int = 10) -> List[QueueEntry]:
        """Get tracks after the current position."""
        if self._current_position < 0:
            return list(self._entries[:limit])

        start = self._current_position + 1
        return list(self._entries[start:start + limit])

    def get_history(self, limit: int = 10) -> List[QueueEntry]:
        """Get tracks before the current position (already played)."""
        if self._current_position <= 0:
            return []

        start = max(0, self._current_position - limit)
        return list(self._entries[start:self._current_position])

    # ========================================
    # Serialization
    # ========================================

    def to_dict(self) -> dict:
        """Serialize queue state to a dictionary."""
        current = self.get_current()
        return {
            'chat_id': self._chat_id,
            'state': self._state.value,
            'state_label': self._state.label_fa,
            'size': len(self._entries),
            'current_position': self._current_position,
            'current_track': current.to_dict() if current else None,
            'loop_mode': self._loop_mode.value,
            'loop_label': self._loop_mode.label_fa,
            'shuffle': self.shuffle_mode.value,
            'shuffle_label': self.shuffle_mode.label_fa,
            'volume': self._volume.to_dict(),
            'upcoming': [e.to_dict() for e in self.get_upcoming(5)],
        }

    # ========================================
    # Helpers
    # ========================================

    def _validate_position(self, position: int) -> None:
        """Validate a 1-indexed position."""
        if position < 1 or position > len(self._entries):
            raise InvalidPositionError(position, len(self._entries))

    def __len__(self) -> int:
        return len(self._entries)

    def __repr__(self) -> str:
        return (
            f'MediaQueue(chat_id={self._chat_id}, '
            f'size={len(self._entries)}, '
            f'state={self._state.value})'
        )
