"""
queue_entry.py

Represents a single track in the queue.

Each entry has:
- Unique ID (for removal/reordering)
- Media source (file path or URL)
- Optional title (for display)
- Who added it (user_id)
- When it was added (timestamp)

SOLID:
- Single Responsibility: represents one queue item
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from bot.services.media.media_source import MediaSource
from bot.services.media.media_types import MediaType


@dataclass
class QueueEntry:
    """A single track in the playback queue."""

    source: MediaSource
    title: Optional[str] = None
    added_by_user_id: Optional[int] = None
    added_at: datetime = field(default_factory=datetime.utcnow)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])

    # Populated after validation/probing
    duration_seconds: Optional[float] = None
    media_type: Optional[MediaType] = None

    @classmethod
    def from_path(
        cls,
        path: str,
        title: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> 'QueueEntry':
        """Create an entry from a file path or URL."""
        source = MediaSource.from_string(path, title=title)
        return cls(
            source=source,
            title=title or source.display_name,
            added_by_user_id=user_id,
        )

    @property
    def display_title(self) -> str:
        """Get a human-readable title for this entry."""
        if self.title:
            return self.title
        return self.source.display_name

    @property
    def duration_formatted(self) -> str:
        """Format duration as MM:SS or HH:MM:SS."""
        if self.duration_seconds is None:
            return '??:??'

        total = int(self.duration_seconds)
        h = total // 3600
        m = (total % 3600) // 60
        s = total % 60

        if h > 0:
            return f'{h:02d}:{m:02d}:{s:02d}'
        return f'{m:02d}:{s:02d}'

    @property
    def type_icon(self) -> str:
        """Get an icon based on media type."""
        if self.media_type == MediaType.VIDEO:
            return '🎬'
        return '🎵'

    def to_dict(self) -> dict:
        """Serialize to dictionary (for logging/status)."""
        return {
            'id': self.id,
            'title': self.display_title,
            'duration': self.duration_formatted,
            'duration_seconds': self.duration_seconds,
            'type': self.media_type.value if self.media_type else None,
            'source': self.source.path,
            'added_by': self.added_by_user_id,
            'added_at': self.added_at.isoformat() if self.added_at else None,
        }

    def __str__(self) -> str:
        return f'QueueEntry({self.display_title})'

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, QueueEntry):
            return False
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)
