"""
media_player.py

Media player command handlers:
- /play <file_path_or_url> — start playing media
- /pause — pause playback
- /resume — resume paused playback
- /stop — stop playback
- /mp_status — show playback status

All commands are admin-only.

SOLID:
- Single Responsibility: each handler does one media operation
- Dependency Inversion: depends on MediaPlayerManager
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.models.user import User
from bot.services.media.exceptions import (
    FFmpegNotAvailableError,
    MediaPlayerAlreadyPlayingError,
    MediaPlayerNotInitializedError,
    MediaPlayerNotPlayingError,
    MediaNotFoundError,
    MediaNotSupportedError,
    MediaTooLargeError,
    MediaTooLongError,
    ResourceLimitExceededError,
)
from bot.services.media.media_source import MediaSource
from bot.services.media.media_types import MediaQuality


class PlayCommand(BaseCommandHandler):
    """/play <path_or_url> — start playing media."""

    command = 'play'
    description = 'پخش فایل رسانه (آهنگ/ویدیو)'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        # Parse the source (file path or URL)
        if not message.command or len(message.command) < 2:
            await message.reply(Messages.MP_NO_FILE)
            return

        source_str = message.command[1]
        # Support optional quality argument: /play path quality
        quality = MediaQuality.MEDIUM
        if len(message.command) >= 3:
            try:
                quality = MediaQuality(message.command[2].lower())
            except ValueError:
                pass  # Use default

        # Get the media player manager
        from bot.services.media.registry import get_media_player_manager
        manager = get_media_player_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.MP_NOT_STARTED)
            return

        # Send loading message
        status_msg = await message.reply(Messages.MP_LOADING)

        try:
            source = MediaSource.from_string(source_str)
            info = await manager.play(
                chat_id=message.chat.id,
                source=source,
                quality=quality,
            )

            # Build "now playing" message
            status = await manager.get_status(message.chat.id)
            await status_msg.edit(Messages.mp_now_playing(status))

        except MediaPlayerAlreadyPlayingError:
            await status_msg.edit(Messages.MP_ALREADY_PLAYING)
        except MediaNotFoundError:
            await status_msg.edit(Messages.MP_FILE_NOT_FOUND)
        except MediaNotSupportedError:
            await status_msg.edit(Messages.MP_FORMAT_NOT_SUPPORTED)
        except MediaTooLargeError:
            await status_msg.edit(Messages.MP_FILE_TOO_LARGE)
        except MediaTooLongError:
            await status_msg.edit(Messages.MP_FILE_TOO_LONG)
        except FFmpegNotAvailableError:
            await status_msg.edit(Messages.MP_FFMPEG_NOT_FOUND)
        except ResourceLimitExceededError:
            await status_msg.edit(Messages.MP_RESOURCE_LIMIT)
        except Exception as e:
            logger.error('Play command failed', error=str(e), exc_info=True)
            await status_msg.edit(Messages.MP_FFMPEG_ERROR)


class PauseCommand(BaseCommandHandler):
    """/pause — pause playback."""

    command = 'pause'
    description = 'توقف موقت پخش'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.media.registry import get_media_player_manager
        manager = get_media_player_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.MP_NOT_STARTED)
            return

        try:
            await manager.pause(message.chat.id)
            await message.reply(Messages.MP_PAUSED)
        except MediaPlayerNotPlayingError:
            await message.reply(Messages.MP_NOT_PLAYING)


class ResumeCommand(BaseCommandHandler):
    """/resume — resume paused playback."""

    command = 'resume'
    description = 'ادامه پخش متوقف‌شده'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.media.registry import get_media_player_manager
        manager = get_media_player_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.MP_NOT_STARTED)
            return

        try:
            await manager.resume(message.chat.id)
            await message.reply(Messages.MP_RESUMED)
        except MediaPlayerNotPlayingError:
            await message.reply(Messages.MP_NOT_PLAYING)


class StopCommand(BaseCommandHandler):
    """/stop — stop playback."""

    command = 'stop'
    description = 'توقف پخش رسانه'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.media.registry import get_media_player_manager
        manager = get_media_player_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.MP_NOT_STARTED)
            return

        await manager.stop(message.chat.id, reason='manual /stop')
        await message.reply(Messages.MP_STOPPED)


class MpStatusCommand(BaseCommandHandler):
    """/mp_status — show media playback status."""

    command = 'mp_status'
    description = 'نمایش وضعیت پخش رسانه'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.media.registry import get_media_player_manager
        manager = get_media_player_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.MP_NOT_STARTED)
            return

        status = await manager.get_status(message.chat.id)
        await message.reply(Messages.mp_status(status))


# ========================================
# Registration
# ========================================

def register(app: Client) -> None:
    """Register all media player command handlers."""
    handlers = [
        PlayCommand(),
        PauseCommand(),
        ResumeCommand(),
        StopCommand(),
        MpStatusCommand(),
    ]

    for handler in handlers:
        @app.on_message(filters.command(handler.command))
        async def _wrapper(
            client: Client,
            message: Message,
            _h: BaseCommandHandler = handler,
        ) -> None:
            await _h.execute(client, message)

        logger.debug('Registered media command', command=handler.command)
