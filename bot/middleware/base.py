"""
base.py

Base middleware class for Pyrogram.

Pyrogram v2 supports middleware via decorators, but a class-based
approach provides better structure and testability.

Each middleware:
- Runs BEFORE handlers (group=1, while handlers are group=0)
- Can stop processing by NOT calling continue_propagation()
- Can attach data to the update for handlers to read

SOLID:
- Single Responsibility: each middleware does one thing
- Open/Closed: new middleware can be added without modifying existing ones
"""

from abc import ABC, abstractmethod
from typing import Any, Callable, Awaitable

from pyrogram import Client
from pyrogram.types import Message, CallbackQuery
from pyrogram.filters import Filter
from pyrogram.handlers import MessageHandler

from bot.core.logger import logger


# Type alias for the next handler in the chain
NextHandler = Callable[[Client, Any], Awaitable[None]]


class BaseMiddleware(ABC):
    """
    Abstract base class for all middleware.

    Subclasses must implement the `process` method.
    They should call `await next(client, update)` to continue
    the handler chain, or simply return to stop propagation.
    """

    def __init__(self, filter: Filter | None = None) -> None:
        """
        Initialize the middleware.

        Args:
            filter: Optional Pyrogram filter. Only matching updates
                   will be processed by this middleware.
        """
        self.filter = filter

    @abstractmethod
    async def process(
        self,
        client: Client,
        update: Message | CallbackQuery,
        next: NextHandler,
    ) -> None:
        """
        Process the update.

        Call `await next(client, update)` to continue to the next
        middleware or handler. Return without calling to stop.
        """
        ...

    def create_handler(self) -> MessageHandler:
        """
        Create a Pyrogram MessageHandler that wraps this middleware.

        The handler runs at group=1 (before user handlers at group=0)
        and calls the middleware's process() method.
        """
        async def handler(client: Client, update: Message | CallbackQuery) -> None:
            # Create a no-op "next" that continues propagation
            async def next(_: Client, __: Message | CallbackQuery) -> None:
                await client.continue_propagation()

            try:
                await self.process(client, update, next)
            except StopPropagation:
                raise
            except Exception as e:
                logger.error(
                    'Middleware error',
                    middleware=self.__class__.__name__,
                    error=str(e),
                    exc_info=True,
                )
                # Continue propagation to let error handler deal with it
                await client.continue_propagation()

        return MessageHandler(handler, self.filter)
