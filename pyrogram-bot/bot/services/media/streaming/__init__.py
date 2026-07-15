"""Media streaming package."""

from bot.services.media.streaming.stream_sink_interface import IStreamSink
from bot.services.media.streaming.mock_stream_sink import MockStreamSink
from bot.services.media.streaming.adapter_stream_sink import AdapterStreamSink
from bot.services.media.streaming.factory import create_stream_sink

# PyTgCallsStreamSink is only available if pytgcalls is installed
try:
    from bot.services.media.streaming.pytgcalls_stream_sink import (
        PyTgCallsStreamSink,
        _is_pytgcalls_available,
    )
except Exception:
    PyTgCallsStreamSink = None  # type: ignore
    _is_pytgcalls_available = lambda: False  # type: ignore

__all__ = [
    'IStreamSink',
    'MockStreamSink',
    'PyTgCallsStreamSink',
    'AdapterStreamSink',
    'create_stream_sink',
    '_is_pytgcalls_available',
]
