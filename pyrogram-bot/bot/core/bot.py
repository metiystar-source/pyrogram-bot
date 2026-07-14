"""
bot.py

Pyrogram Client factory and lifecycle management.

Features:
- Creates and configures the Pyrogram Client
- Registers all handlers (command, callback, message)
- Registers all middlewares
- Provides graceful start/stop

SOLID:
- Single Responsibility: only manages the bot lifecycle
"""

from pyrogram import Client

from bot.core.config import settings
from bot.core.logger import logger


def create_bot() -> Client:
    """
    Create and configure the Pyrogram Client.

    The client is NOT started here. Call start_bot() to start it.
    """
    logger.info('Creating Pyrogram client...', bot_name=settings.BOT_NAME)

    app = Client(
        name='pyrogram_bot',
        api_id=settings.API_ID,
        api_hash=settings.API_HASH,
        bot_token=settings.BOT_TOKEN,
        in_memory=True,  # Don't persist session file
        workers=4,  # Number of worker threads
        max_concurrent_transmissions=1,
    )

    # Register handlers and middleware
    _register_handlers(app)
    _register_middleware(app)

    logger.info('Pyrogram client created')
    return app


def _register_handlers(app: Client) -> None:
    """
    Register all handlers (command, callback, message) with the bot.

    Each handler module exports a `register(app)` function.
    """
    logger.info('Registering handlers...')

    # Command handlers
    from bot.handlers.command import start, help, admin, ping, voice_chat

    start.register(app)
    help.register(app)
    admin.register(app)
    ping.register(app)
    voice_chat.register(app)

    # Callback handlers
    from bot.handlers.callback import main_menu, profile

    main_menu.register(app)
    profile.register(app)

    # Message handlers
    from bot.handlers.message import echo, welcome

    echo.register(app)
    welcome.register(app)

    logger.info('All handlers registered')


def _register_middleware(app: Client) -> None:
    """
    Register all middleware with the bot.

    Pyrogram v2 middleware is registered via the `on_message` group=1
    pattern (middleware runs before handlers at group=0).
    """
    logger.info('Registering middleware...')

    from bot.middleware.logging import LoggingMiddleware
    from bot.middleware.auth import AuthMiddleware
    from bot.middleware.rate_limit import RateLimitMiddleware

    # Middleware order matters! They run in registration order.
    # Logging first (so all requests are logged),
    # then auth (so we know who the user is),
    # then rate limiting (per-user).
    logging_mw = LoggingMiddleware()
    auth_mw = AuthMiddleware()
    rate_limit_mw = RateLimitMiddleware()

    # Register as group=1 (runs before group=0 handlers)
    app.add_handler(logging_mw.create_handler(), group=1)
    app.add_handler(auth_mw.create_handler(), group=1)
    app.add_handler(rate_limit_mw.create_handler(), group=1)

    logger.info('All middleware registered')


async def start_bot(app: Client) -> None:
    """
    Start the bot:
    - Initialize database
    - Start the Pyrogram client
    - Start the Voice Chat Manager
    - Log bot info
    """
    from bot.core.database import init_db
    from bot.services.voice.manager import VoiceChatManager
    from bot.services.voice.registry import set_voice_chat_manager

    logger.info('Starting bot...')

    # Initialize database
    await init_db()

    # Start Pyrogram
    await app.start()

    # Start Voice Chat Manager
    logger.info('Starting Voice Chat Manager...')
    vc_manager = VoiceChatManager(pyrogram_client=app)

    # Subscribe to VC events for logging
    async def _on_joined(event):
        logger.info('VC event: JOINED', chat_id=event.chat_id)

    async def _on_left(event):
        logger.info('VC event: LEFT', chat_id=event.chat_id, reason=event.reason)

    async def _on_reconnect_attempt(event):
        logger.info(
            'VC event: RECONNECT_ATTEMPT',
            chat_id=event.chat_id,
            attempt=event.attempt,
        )

    async def _on_reconnect_success(event):
        logger.info('VC event: RECONNECT_SUCCESS', chat_id=event.chat_id, attempt=event.attempt)

    async def _on_reconnect_failed(event):
        logger.error('VC event: RECONNECT_FAILED', chat_id=event.chat_id, attempt=event.attempt)

    vc_manager.on_joined(_on_joined)
    vc_manager.on_left(_on_left)
    vc_manager.on_reconnect_attempt(_on_reconnect_attempt)
    vc_manager.on_reconnect_success(_on_reconnect_success)
    vc_manager.on_reconnect_failed(_on_reconnect_failed)

    try:
        await vc_manager.start()
        set_voice_chat_manager(vc_manager)
        logger.info('Voice Chat Manager started')
    except Exception as e:
        logger.warning(
            'Voice Chat Manager failed to start (voice chat features will be disabled)',
            error=str(e),
            exc_info=True,
        )
        # Don't fail bot startup if VC fails
        # The /vc_* commands will report VC_NOT_STARTED

    # Get bot info
    me = await app.get_me()
    logger.info(
        'Bot started successfully',
        bot_id=me.id,
        bot_username=me.username,
        bot_name=me.first_name,
    )

    # Log startup banner
    print('\n' + '=' * 50)
    print(f'  🤖 {me.first_name} فعال شد')
    print(f'  👥 Username: @{me.username}')
    print(f'  🆔 ID: {me.id}')
    print(f'  🌍 Environment: {settings.ENVIRONMENT}')
    print('=' * 50 + '\n')


async def stop_bot(app: Client) -> None:
    """
    Stop the bot gracefully:
    - Stop the Voice Chat Manager
    - Stop the Pyrogram client
    - Close database connections
    """
    from bot.core.database import close_db
    from bot.services.voice.registry import get_voice_chat_manager, clear_voice_chat_manager

    logger.info('Stopping bot...')

    # Stop Voice Chat Manager first
    vc_manager = get_voice_chat_manager()
    if vc_manager is not None:
        try:
            await vc_manager.stop()
            logger.info('Voice Chat Manager stopped')
        except Exception as e:
            logger.warning('Error stopping Voice Chat Manager', error=str(e))
        clear_voice_chat_manager()

    await app.stop()
    await close_db()

    logger.info('Bot stopped. Goodbye!')
