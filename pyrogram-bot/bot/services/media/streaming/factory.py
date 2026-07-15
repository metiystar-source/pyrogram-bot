"""
factory.py

Factory for creating the best available IStreamSink implementation.

Selection logic:
1. If pytgcalls is installed AND a VoiceChatManager is available
   → PyTgCallsStreamSink (real streaming)
2. Otherwise → MockStreamSink (logs only, no real audio)

SOLID:
- Single Responsibility: only creates stream sink instances
- Open/Closed: new implementations can be added
"""

from typing import Optional

from bot.core.logger import logger
from bot.services.media.streaming.stream_sink_interface import IStreamSink
from bot.services.media.streaming.mock_stream_sink import MockStreamSink


def create_stream_sink(
    voice_chat_manager: Optional[object] = None,
    force_mock: bool = False,
) -> IStreamSink:
    """
    Create the best available stream sink.

    Args:
        voice_chat_manager: The VoiceChatManager instance (for PyTgCalls)
        force_mock: If True, always return MockStreamSink (for testing)

    Returns:
        An IStreamSink implementation
    """
    if force_mock:
        logger.info('Using MockStreamSink (forced)')
        return MockStreamSink()

    # Try to use PyTgCalls
    try:
        from bot.services.media.streaming.pytgcalls_stream_sink import (
            PyTgCallsStreamSink,
            _is_pytgcalls_available,
        )

        if _is_pytgcalls_available():
            logger.info('Using PyTgCallsStreamSink (real audio streaming)')
            return PyTgCallsStreamSink(voice_chat_manager=voice_chat_manager)
    except Exception as e:
        logger.warning(
            'Failed to create PyTgCallsStreamSink, falling back to Mock',
            error=str(e),
        )

    # Fall back to mock
    logger.warning(
        'pytgcalls not available. Using MockStreamSink. '
        'Audio will not be sent to voice chat. '
        'Install with: pip install pytgcalls tgcalls'
    )
    return MockStreamSink()
