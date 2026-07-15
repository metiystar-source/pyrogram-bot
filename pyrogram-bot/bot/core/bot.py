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
    from bot.handlers.command import start, help, admin, ping, voice_chat, media_player, queue, performance

    start.register(app)
    help.register(app)
    admin.register(app)
    ping.register(app)
    voice_chat.register(app)
    media_player.register(app)
    queue.register(app)
    performance.register(app)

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
    from bot.middleware.permission import PermissionMiddleware
    from bot.middleware.rate_limit import RateLimitMiddleware

    # Middleware order matters! They run in registration order.
    # 1. Logging first (so all requests are logged)
    # 2. Auth (creates/updates user, attaches to update)
    # 3. Permission (blocks banned users after auth)
    # 4. Rate limiting (per-user, after auth)
    logging_mw = LoggingMiddleware()
    auth_mw = AuthMiddleware()
    permission_mw = PermissionMiddleware()
    rate_limit_mw = RateLimitMiddleware()

    # Register as group=1 (runs before group=0 handlers)
    app.add_handler(logging_mw.create_handler(), group=1)
    app.add_handler(auth_mw.create_handler(), group=1)
    app.add_handler(permission_mw.create_handler(), group=1)
    app.add_handler(rate_limit_mw.create_handler(), group=1)

    logger.info('All middleware registered')


async def start_bot(app: Client) -> None:
    """
    Start the bot:
    - Initialize database
    - Start the Pyrogram client
    - Start the Voice Chat Manager
    - Start the Media Player Manager
    - Log bot info
    """
    from bot.core.database import init_db
    from bot.core.redis_client import init_redis
    from bot.services.voice.manager import VoiceChatManager
    from bot.services.voice.registry import set_voice_chat_manager
    from bot.services.media.manager import MediaPlayerManager
    from bot.services.media.registry import set_media_player_manager
    from bot.services.media.player import ensure_ffmpeg_available
    from bot.services.queue.queue_manager import QueueManager
    from bot.services.queue.registry import set_queue_manager
    from bot.services.security.security_manager import SecurityManager
    from bot.services.security.registry import set_security_manager
    from bot.services.cache.performance_monitor import get_performance_monitor
    from bot.services.cache.cleanup_service import get_cleanup_service

    logger.info('Starting bot...')

    # Initialize database
    await init_db()

    # Initialize Redis/cache
    await init_redis()

    # Start performance monitor
    monitor = get_performance_monitor()
    await monitor.start()

    # Start cleanup service
    cleanup = get_cleanup_service()
    await cleanup.start()

    # Start Pyrogram
    await app.start()

    # Start Security Manager (before other services that depend on it)
    logger.info('Starting Security Manager...')
    security_manager = SecurityManager()
    try:
        await security_manager.start()
        set_security_manager(security_manager)
        logger.info('Security Manager started')
    except Exception as e:
        logger.warning(
            'Security Manager failed to start',
            error=str(e),
            exc_info=True,
        )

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

    # Start Media Player Manager
    logger.info('Starting Media Player Manager...')

    # Stream sink: send audio bytes to the voice chat
    # This is a placeholder — in a real deployment, this would call
    # pytgcalls to stream the audio to the voice chat.
    async def _stream_sink(chat_id: int, data: bytes) -> None:
        """Send audio bytes to the voice chat for the given chat."""
        # In production, this would be:
        # vc_manager = get_voice_chat_manager()
        # if vc_manager and vc_manager.is_started:
        #     await vc_manager.send_audio(chat_id, data)
        # For now, we just log the chunk size (debug level only)
        logger.debug('Audio chunk sent', chat_id=chat_id, bytes=len(data))

    # Check if FFmpeg is available
    ffmpeg_available = True
    try:
        await ensure_ffmpeg_available()
    except Exception as e:
        logger.warning(
            'FFmpeg not available (media player features will be disabled)',
            error=str(e),
        )
        ffmpeg_available = False

    mp_manager = MediaPlayerManager(
        stream_sink=_stream_sink,
        use_mock_player=not ffmpeg_available,
    )

    # Subscribe to media player events for logging
    async def _on_media_event(event_data):
        event_type = event_data.get('event_type', 'unknown')
        chat_id = event_data.get('chat_id')
        logger.info(
            'Media event',
            event_type=event_type,
            chat_id=chat_id,
        )

    mp_manager.on_event(_on_media_event)

    try:
        await mp_manager.start()
        set_media_player_manager(mp_manager)
        logger.info('Media Player Manager started')
    except Exception as e:
        logger.warning(
            'Media Player Manager failed to start',
            error=str(e),
            exc_info=True,
        )

    # Start Queue Manager (depends on Media Player Manager)
    logger.info('Starting Queue Manager...')
    qm_manager = QueueManager(media_player_manager=mp_manager if mp_manager._started else None)

    # Subscribe to queue events for logging
    async def _on_queue_event(event_data):
        event_type = event_data.get('event_type', 'unknown')
        chat_id = event_data.get('chat_id')
        logger.info('Queue event', event_type=event_type, chat_id=chat_id)

    qm_manager.on_event(_on_queue_event)

    try:
        await qm_manager.start()
        set_queue_manager(qm_manager)
        logger.info('Queue Manager started')
    except Exception as e:
        logger.warning(
            'Queue Manager failed to start',
            error=str(e),
            exc_info=True,
        )

    # Get bot info
    me = await app.get_me()
    logger.info(
        'Bot started successfully',
        bot_id=me.id,
        bot_username=me.username,
        bot_name=me.first_name,
    )

    # Log startup banner
    banner = (
        f'\n{"=" * 50}\n'
        f'  🤖 {me.first_name} فعال شد\n'
        f'  👥 Username: @{me.username}\n'
        f'  🆔 ID: {me.id}\n'
        f'  🌍 Environment: {settings.ENVIRONMENT}\n'
        f'  🎵 FFmpeg: {"✅" if ffmpeg_available else "❌"}\n'
        f'{"=" * 50}\n'
    )
    logger.info(banner)


async def stop_bot(app: Client) -> None:
    """
    Stop the bot gracefully:
    - Stop the Media Player Manager
    - Stop the Voice Chat Manager
    - Stop the Pyrogram client
    - Close database connections
    """
    from bot.core.database import close_db
    from bot.core.redis_client import close_redis
    from bot.services.voice.registry import get_voice_chat_manager, clear_voice_chat_manager
    from bot.services.media.registry import get_media_player_manager, clear_media_player_manager
    from bot.services.queue.registry import get_queue_manager, clear_queue_manager
    from bot.services.security.registry import get_security_manager, clear_security_manager
    from bot.services.cache.performance_monitor import get_performance_monitor
    from bot.services.cache.cleanup_service import get_cleanup_service

    logger.info('Stopping bot...')

    # Stop Queue Manager first (stops all queue playback)
    qm_manager = get_queue_manager()
    if qm_manager is not None:
        try:
            await qm_manager.shutdown()
            logger.info('Queue Manager stopped')
        except Exception as e:
            logger.warning('Error stopping Queue Manager', error=str(e))
        clear_queue_manager()

    # Stop Media Player Manager (so streams stop before VC)
    mp_manager = get_media_player_manager()
    if mp_manager is not None:
        try:
            await mp_manager.shutdown()
            logger.info('Media Player Manager stopped')
        except Exception as e:
            logger.warning('Error stopping Media Player Manager', error=str(e))
        clear_media_player_manager()

    # Stop Voice Chat Manager
    vc_manager = get_voice_chat_manager()
    if vc_manager is not None:
        try:
            await vc_manager.stop()
            logger.info('Voice Chat Manager stopped')
        except Exception as e:
            logger.warning('Error stopping Voice Chat Manager', error=str(e))
        clear_voice_chat_manager()

    # Stop Security Manager
    security_manager = get_security_manager()
    if security_manager is not None:
        try:
            await security_manager.stop()
            logger.info('Security Manager stopped')
        except Exception as e:
            logger.warning('Error stopping Security Manager', error=str(e))
        clear_security_manager()

    # Stop cleanup service
    cleanup = get_cleanup_service()
    try:
        await cleanup.stop()
        logger.info('Cleanup service stopped')
    except Exception as e:
        logger.warning('Error stopping cleanup service', error=str(e))

    # Stop performance monitor
    monitor = get_performance_monitor()
    try:
        await monitor.stop()
        logger.info('Performance monitor stopped')
    except Exception as e:
        logger.warning('Error stopping performance monitor', error=str(e))

    await app.stop()

    # Close Redis
    await close_redis()
    logger.info('Redis disconnected')

    await close_db()

    logger.info('Bot stopped. Goodbye!')
