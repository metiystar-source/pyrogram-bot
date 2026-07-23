"""
factory.py

Factory for creating IMediaPlayer implementations.

SOLID:
- Single Responsibility: only creates player instances
"""

from bot.services.media.player.ffmpeg_player import FFmpegPlayer
from bot.services.media.player.mock_player import MockPlayer
from bot.services.media.player.player_interface import IMediaPlayer


def create_media_player(force_mock: bool = False) -> IMediaPlayer:
    """
    Create a media player instance.

    Args:
        force_mock: If True, return a MockPlayer (for testing)

    Returns:
        An IMediaPlayer implementation
    """
    if force_mock:
        return MockPlayer()
    return FFmpegPlayer()
