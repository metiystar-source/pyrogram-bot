"""
adapter_stream_sink.py

Adapter that bridges IStreamSink (new interface) to the StreamSink
callback type (old interface used by MediaPlayerManager).

The MediaPlayerManager expects a `StreamSink = Callable[[int, bytes], Awaitable[None]]`
for its `stream_sink` parameter. This adapter wraps an IStreamSink
implementation and provides that callable interface.

Additionally, it manages the start/stop lifecycle automatically:
- On first `send()` for a chat → calls `start()`
- On media player stop/finish → calls `stop()`

SOLID:
- Adapter Pattern: adapts IStreamSink to the callable interface
- Single Responsibility: only bridges the two interfaces
"""

from typing import Optional

from bot.core.logger import logger
from bot.services.media.streaming.stream_sink_interface import IStreamSink


class AdapterStreamSink:
    """
    Adapts an IStreamSink to the callable StreamSink interface.

    Also listens to media player events to manage the stream lifecycle:
    - On 'started' event → calls sink.start(chat_id)
    - On 'finished'/'stopped'/'error' event → calls sink.stop(chat_id)

    Usage:
        sink = PyTgCallsStreamSink(vc_manager)
        adapter = AdapterStreamSink(sink)

        # Pass the callable to MediaPlayerManager
        mp_manager = MediaPlayerManager(stream_sink=adapter.get_callback())

        # Subscribe to events for lifecycle management
        mp_manager.on_event(adapter.get_event_handler())
    """

    def __init__(self, stream_sink: IStreamSink) -> None:
        self._sink = stream_sink
        self._started_chats: set[int] = set()

    def get_callback(self):
        """
        Get a callable that matches the StreamSink type signature.

        This is passed to MediaPlayerManager as the stream_sink parameter.
        """
        async def callback(chat_id: int, data: bytes) -> None:
            # Auto-start on first send
            if chat_id not in self._started_chats:
                try:
                    await self._sink.start(chat_id)
                    self._started_chats.add(chat_id)
                except Exception as e:
                    logger.error(
                        'StreamSink: failed to start',
                        chat_id=chat_id,
                        error=str(e),
                    )
                    return

            # Send the audio data
            try:
                await self._sink.send(chat_id, data)
            except Exception as e:
                logger.error(
                    'StreamSink: failed to send',
                    chat_id=chat_id,
                    error=str(e),
                    bytes=len(data),
                )

        return callback

    def get_event_handler(self):
        """
        Get an event handler for MediaPlayerManager events.

        This manages the stream lifecycle:
        - On 'started' → ensure stream is started
        - On 'finished'/'stopped'/'error' → stop the stream
        """
        async def handler(event_data: dict) -> None:
            event_type = event_data.get('event_type')
            chat_id = event_data.get('chat_id')

            if chat_id is None:
                return

            chat_id = int(chat_id)

            if event_type in ('finished', 'stopped', 'error'):
                # Stop the stream
                if chat_id in self._started_chats:
                    try:
                        await self._sink.stop(chat_id)
                    except Exception as e:
                        logger.warning(
                            'StreamSink: failed to stop',
                            chat_id=chat_id,
                            error=str(e),
                        )
                    finally:
                        self._started_chats.discard(chat_id)

        return handler

    @property
    def sink(self) -> IStreamSink:
        """Get the underlying IStreamSink."""
        return self._sink

    def is_active(self, chat_id: int) -> bool:
        """Check if streaming is active for a chat."""
        return chat_id in self._started_chats

    async def stop_all(self) -> None:
        """Stop all active streams (call on shutdown)."""
        for chat_id in list(self._started_chats):
            try:
                await self._sink.stop(chat_id)
            except Exception as e:
                logger.warning(
                    'StreamSink: failed to stop during shutdown',
                    chat_id=chat_id,
                    error=str(e),
                )
        self._started_chats.clear()
