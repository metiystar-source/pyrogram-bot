"""
main.py

Entry point for the Pyrogram bot.

Starts the bot with graceful shutdown support.
"""

import asyncio
import signal
import sys

from bot.core.bot import create_bot, start_bot, stop_bot
from bot.core.config import settings
from bot.core.logger import logger


async def main() -> None:
    """Main entry point."""
    # Create the bot
    app = create_bot()

    # Set up signal handlers for graceful shutdown
    loop = asyncio.get_running_loop()

    shutdown_event = asyncio.Event()

    def _signal_handler() -> None:
        logger.info('Shutdown signal received')
        shutdown_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _signal_handler)
        except NotImplementedError:
            # Windows doesn't support add_signal_handler
            signal.signal(sig, lambda *_: _signal_handler())

    # Start the bot
    await start_bot(app)

    # Wait for shutdown signal
    logger.info('Bot is running. Press Ctrl+C to stop.')
    await shutdown_event.wait()

    # Graceful shutdown
    await stop_bot(app)


def run() -> None:
    """Run the bot with error handling."""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info('Bot stopped by user')
    except Exception as e:
        logger.critical('Fatal error', error=str(e), exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    run()
