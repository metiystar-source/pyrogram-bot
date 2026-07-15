"""
rate_limit.py

Rate limiting middleware.

Limits how many updates a user can send within a time window.
Uses an in-memory dict (per-process). For multi-process deployments,
replace with Redis.

Configuration:
- RATE_LIMIT_ENABLED (env): enable/disable
- RATE_LIMIT_WINDOW (env): window in seconds
- RATE_LIMIT_MAX (env): max updates per window

SOLID:
- Single Responsibility: only rate limits
"""

import time
from collections import defaultdict
from typing import Callable, Awaitable

from pyrogram import Client
from pyrogram.types import Message, CallbackQuery

from bot.core.config import settings
from bot.core.logger import logger
from bot.i18n.messages import Messages
from bot.middleware.base import BaseMiddleware, NextHandler


class RateLimitMiddleware(BaseMiddleware):
    """Limits updates per user within a time window."""

    def __init__(self) -> None:
        super().__init__()
        self.enabled = settings.RATE_LIMIT_ENABLED
        self.window = settings.RATE_LIMIT_WINDOW
        self.max = settings.RATE_LIMIT_MAX
        # user_id -> list of timestamps
        self._requests: dict[int, list[float]] = defaultdict(list)

    async def process(
        self,
        client: Client,
        update: Message | CallbackQuery,
        next: NextHandler,
    ) -> None:
        if not self.enabled:
            await next(client, update)
            return

        user = update.from_user
        if not user:
            await next(client, update)
            return

        # Owner is exempt from rate limiting
        if user.id == settings.BOT_OWNER_ID:
            await next(client, update)
            return

        now = time.time()
        user_requests = self._requests[user.id]

        # Remove old timestamps (outside the window)
        cutoff = now - self.window
        self._requests[user.id] = [t for t in user_requests if t > cutoff]

        # Check if user exceeded the limit
        if len(self._requests[user.id]) >= self.max:
            logger.warning(
                'Rate limit exceeded',
                user_id=user.id,
                requests=len(self._requests[user.id]),
                limit=self.max,
            )
            try:
                if isinstance(update, Message):
                    await update.reply(Messages.RATE_LIMITED)
                elif isinstance(update, CallbackQuery):
                    await update.answer(Messages.RATE_LIMITED, show_alert=True)
            except Exception as e:
                logger.error('Failed to send rate limit message', error=str(e))
            return  # Stop propagation

        # Record this request
        self._requests[user.id].append(now)

        # Continue to next middleware/handler
        await next(client, update)

    def cleanup_old(self) -> None:
        """Remove old entries to prevent memory growth. Call periodically."""
        now = time.time()
        cutoff = now - self.window
        for user_id in list(self._requests.keys()):
            self._requests[user_id] = [t for t in self._requests[user_id] if t > cutoff]
            if not self._requests[user_id]:
                del self._requests[user_id]
