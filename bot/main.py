"""
main.py

Entry point for the Pyrogram bot.

Features:
- Starts the bot with all services
- Starts the Health Check HTTP server
- Handles graceful shutdown (SIGINT, SIGTERM)
- Auto-restart on unexpected errors (configurable)
- Proper signal forwarding (for Docker tini)
"""

import asyncio
import os
import signal
import sys
import time
from typing import Optional

from bot.core.config import settings
from bot.core.logger import logger


# ============================================
# Configuration
# ============================================

# Auto-restart configuration
AUTO_RESTART = os.environ.get('AUTO_RESTART', 'true').lower() in ('true', '1', 'yes')
MAX_RESTART_ATTEMPTS = int(os.environ.get('MAX_RESTART_ATTEMPTS', '5'))
RESTART_DELAY_SECONDS = int(os.environ.get('RESTART_DELAY_SECONDS', '10'))


async def run_bot_once() -> bool:
    """
    Run the bot once.

    Returns:
        True if the bot shut down gracefully (should NOT restart),
        False if it crashed (should restart).
    """
    from bot.core.bot import create_bot, start_bot, stop_bot
    from bot.health.health_server import get_health_server

    # Create the bot
    app = create_bot()

    # Set up signal handlers for graceful shutdown
    loop = asyncio.get_running_loop()

    shutdown_event = asyncio.Event()
    shutdown_reason: list[str] = []

    def _signal_handler(reason: str) -> None:
        if not shutdown_event.is_set():
            logger.info('Shutdown signal received', reason=reason)
            shutdown_reason.append(reason)
            shutdown_event.set()

    for sig, name in [(signal.SIGINT, 'SIGINT'), (signal.SIGTERM, 'SIGTERM')]:
        try:
            loop.add_signal_handler(sig, lambda n=name: _signal_handler(n))
        except NotImplementedError:
            # Windows doesn't support add_signal_handler
            signal.signal(sig, lambda *_: _signal_handler(name))

    # Start the health check server FIRST (so Docker sees us as alive)
    health_server = get_health_server()
    await health_server.start()

    try:
        # Start the bot
        await start_bot(app)

        # Mark as ready
        health_server.mark_bot_ready()

        # Wait for shutdown signal
        logger.info('Bot is running. Press Ctrl+C to stop.')
        await shutdown_event.wait()

        # Graceful shutdown
        health_server.mark_bot_not_ready()
        await stop_bot(app)

        logger.info('Bot shut down gracefully', reason=shutdown_reason[0] if shutdown_reason else 'unknown')
        return True  # Graceful shutdown — don't restart

    except Exception as e:
        logger.critical(
            'Bot crashed with fatal error',
            error=str(e),
            exc_info=True,
        )
        health_server.mark_bot_not_ready()
        return False  # Crash — should restart

    finally:
        await health_server.stop()


async def main_with_auto_restart() -> None:
    """
    Main loop with auto-restart support.

    If the bot crashes, it will be restarted up to MAX_RESTART_ATTEMPTS times.
    Between restarts, there's a delay of RESTART_DELAY_SECONDS.
    """
    restart_count = 0

    while True:
        logger.info(
            'Starting bot',
            attempt=restart_count + 1,
            auto_restart=AUTO_RESTART,
            max_attempts=MAX_RESTART_ATTEMPTS if AUTO_RESTART else 1,
        )

        success = await run_bot_once()

        if success:
            # Graceful shutdown — exit
            logger.info('Bot exited gracefully. Not restarting.')
            break

        # Crash — check if we should restart
        if not AUTO_RESTART:
            logger.error('Bot crashed and auto-restart is disabled. Exiting.')
            sys.exit(1)

        restart_count += 1

        if restart_count >= MAX_RESTART_ATTEMPTS:
            logger.critical(
                'Bot crashed and max restart attempts reached. Giving up.',
                attempts=restart_count,
                max_attempts=MAX_RESTART_ATTEMPTS,
            )
            sys.exit(1)

        logger.warning(
            'Bot crashed. Will restart...',
            attempt=restart_count + 1,
            max_attempts=MAX_RESTART_ATTEMPTS,
            delay_seconds=RESTART_DELAY_SECONDS,
        )

        # Wait before restart
        await asyncio.sleep(RESTART_DELAY_SECONDS)

        # Reset the event loop for the next attempt
        # (some asyncio state may be corrupted after a crash)


def run() -> None:
    """Run the bot with auto-restart support."""
    try:
        asyncio.run(main_with_auto_restart())
    except KeyboardInterrupt:
        logger.info('Bot stopped by user (KeyboardInterrupt)')
    except SystemExit:
        raise
    except Exception as e:
        logger.critical(
            'Fatal error in run()',
            error=str(e),
            exc_info=True,
        )
        sys.exit(1)


if __name__ == '__main__':
    run()
