"""
queue.py

Queue command handlers:
- /qadd <path_or_url>  — add track to queue
- /qplay              — start playing the queue
- /qpause             — pause playback
- /qresume            — resume playback
- /qskip              — skip to next track
- /qprev              — go to previous track
- /qstop              — stop and reset queue
- /qqueue             — show queue list
- /qstatus            — show queue status
- /qloop              — cycle loop mode (NONE → ALL → SINGLE)
- /qshuffle           — toggle shuffle
- /qvolume <0-200>    — set volume
- /qmute              — toggle mute
- /qremove <position> — remove track by position
- /qclear             — clear the queue
- /qjump <position>   — jump to a specific track

All commands are admin-only.

SOLID:
- Single Responsibility: each handler does one queue operation
"""

from pyrogram import Client, filters
from pyrogram.types import Message

from bot.core.logger import logger
from bot.handlers.command.base import BaseCommandHandler
from bot.i18n.messages import Messages
from bot.models.user import User
from bot.services.queue.exceptions import (
    InvalidPositionError,
    InvalidVolumeError,
    QueueEmptyError,
    QueueFullError,
    QueueNotInitializedError,
    QueueNotPlayingError,
)
from bot.services.queue.types import LoopMode, ShuffleMode


class QAddCommand(BaseCommandHandler):
    """/qadd <path_or_url> — add a track to the queue."""

    command = 'qadd'
    description = 'افزودن آهنگ به صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        if not message.command or len(message.command) < 2:
            await message.reply(Messages.QUEUE_NO_SOURCE)
            return

        source = message.command[1]

        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        try:
            position = await manager.add_track(
                chat_id=message.chat.id,
                source=source,
                user_id=user.telegram_id,
            )
            await message.reply(Messages.QUEUE_ADDED.format(position=position))
        except QueueFullError as e:
            await message.reply(Messages.QUEUE_FULL.format(max=e.message))


class QPlayCommand(BaseCommandHandler):
    """/qplay — start playing the queue."""

    command = 'qplay'
    description = 'شروع پخش صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        try:
            await manager.play(message.chat.id)
            status = await manager.get_status(message.chat.id)
            await message.reply(Messages.queue_status(status))
        except QueueEmptyError:
            await message.reply(Messages.QUEUE_EMPTY)
        except Exception as e:
            logger.error('qplay failed', error=str(e))
            await message.reply(Messages.MP_FFMPEG_ERROR)


class QPauseCommand(BaseCommandHandler):
    """/qpause — pause playback."""

    command = 'qpause'
    description = 'توقف موقت صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        try:
            await manager.pause(message.chat.id)
            await message.reply(Messages.MP_PAUSED)
        except QueueNotPlayingError:
            await message.reply(Messages.QUEUE_NOT_PLAYING)


class QResumeCommand(BaseCommandHandler):
    """/qresume — resume paused playback."""

    command = 'qresume'
    description = 'ادامه پخش صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        try:
            await manager.resume(message.chat.id)
            await message.reply(Messages.MP_RESUMED)
        except QueueNotPlayingError:
            await message.reply(Messages.QUEUE_NOT_PLAYING)


class QSkipCommand(BaseCommandHandler):
    """/qskip — skip to next track."""

    command = 'qskip'
    description = 'رفتن به آهنگ بعدی'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        try:
            next_entry = await manager.skip(message.chat.id)
            if next_entry:
                await message.reply(Messages.QUEUE_SKIPPED.format(title=next_entry.display_title))
            else:
                await message.reply(Messages.QUEUE_SKIPPED_END)
        except QueueEmptyError:
            await message.reply(Messages.QUEUE_EMPTY)


class QPrevCommand(BaseCommandHandler):
    """/qprev — go to previous track."""

    command = 'qprev'
    description = 'رفتن به آهنگ قبلی'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        try:
            prev_entry = await manager.previous(message.chat.id)
            if prev_entry:
                await message.reply(Messages.QUEUE_PREVIOUS.format(title=prev_entry.display_title))
            else:
                await message.reply(Messages.QUEUE_NOT_PLAYING)
        except QueueEmptyError:
            await message.reply(Messages.QUEUE_EMPTY)


class QStopCommand(BaseCommandHandler):
    """/qstop — stop and reset queue position."""

    command = 'qstop'
    description = 'توقف و ریست صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        await manager.stop(message.chat.id)
        await message.reply(Messages.QUEUE_STOPPED)


class QQueueCommand(BaseCommandHandler):
    """/qqueue — show the queue list."""

    command = 'qqueue'
    description = 'نمایش لیست صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        status = await manager.get_status(message.chat.id)
        queue = manager.get_queue(message.chat.id)
        tracks = [e.to_dict() for e in queue.get_tracks()]

        await message.reply(Messages.queue_list(tracks, queue.current_position))


class QStatusCommand(BaseCommandHandler):
    """/qstatus — show queue status."""

    command = 'qstatus'
    description = 'نمایش وضعیت صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        status = await manager.get_status(message.chat.id)
        await message.reply(Messages.queue_status(status))


class QLoopCommand(BaseCommandHandler):
    """/qloop — cycle loop mode (NONE → ALL → SINGLE → NONE)."""

    command = 'qloop'
    description = 'تغییر حالت تکرار'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        # Optional: specify mode directly (/qloop all, /qloop single, /qloop none)
        if message.command and len(message.command) > 1:
            mode_str = message.command[1].lower()
            try:
                mode = LoopMode(mode_str)
                await manager.set_loop_mode(message.chat.id, mode)
            except ValueError:
                await message.reply('❌ حالت نامعتبر. استفاده: `/qloop [none|all|single]`')
                return
        else:
            mode = await manager.cycle_loop_mode(message.chat.id)

        await message.reply(Messages.QUEUE_LOOP_CHANGED.format(label=mode.label_fa))


class QShuffleCommand(BaseCommandHandler):
    """/qshuffle — toggle shuffle."""

    command = 'qshuffle'
    description = 'روشن/خاموش کردن شافل'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        # Optional: specify mode directly
        if message.command and len(message.command) > 1:
            mode_str = message.command[1].lower()
            try:
                mode = ShuffleMode(mode_str)
                await manager.set_shuffle(message.chat.id, mode)
            except ValueError:
                await message.reply('❌ حالت نامعتبر. استفاده: `/qshuffle [on|off]`')
                return
        else:
            mode = await manager.toggle_shuffle(message.chat.id)

        await message.reply(Messages.QUEUE_SHUFFLE_CHANGED.format(label=mode.label_fa))


class QVolumeCommand(BaseCommandHandler):
    """/qvolume <0-200> — set volume."""

    command = 'qvolume'
    description = 'تنظیم صدا (0-200)'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        if not message.command or len(message.command) < 2:
            status = await manager.get_status(message.chat.id)
            vol = status.get('volume', {}).get('volume', 100)
            await message.reply(f'🔊 صدای فعلی: {vol}%\nاستفاده: `/qvolume <0-200>`')
            return

        try:
            volume = int(message.command[1])
        except ValueError:
            await message.reply('❌ لطفاً یک عدد بین 0 تا 200 وارد کنید.')
            return

        try:
            new_vol = await manager.set_volume(message.chat.id, volume)
            await message.reply(Messages.QUEUE_VOLUME_SET.format(volume=new_vol))
        except InvalidVolumeError as e:
            await message.reply(e.message)


class QMuteCommand(BaseCommandHandler):
    """/qmute — toggle mute."""

    command = 'qmute'
    description = 'قطع/وصل صدا'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        queue = manager.get_queue(message.chat.id)
        if queue.volume.is_muted:
            vol = await manager.unmute(message.chat.id)
            await message.reply(Messages.QUEUE_VOLUME_UNMUTED.format(volume=vol))
        else:
            await manager.mute(message.chat.id)
            await message.reply(Messages.QUEUE_VOLUME_MUTED)


class QRemoveCommand(BaseCommandHandler):
    """/qremove <position> — remove track by position."""

    command = 'qremove'
    description = 'حذف آهنگ از صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        if not message.command or len(message.command) < 2:
            await message.reply('❌ استفاده: `/qremove <موقعیت>`\nمثال: `/qremove 3`')
            return

        try:
            position = int(message.command[1])
        except ValueError:
            await message.reply('❌ لطفاً یک عدد معتبر وارد کنید.')
            return

        try:
            entry = await manager.remove_track(message.chat.id, position)
            if entry:
                await message.reply(Messages.QUEUE_REMOVED.format(title=entry.display_title))
            else:
                await message.reply('❌ آهنگ یافت نشد.')
        except InvalidPositionError as e:
            await message.reply(Messages.QUEUE_INVALID_POSITION.format(max=e.message.split('')[-1] if 'تا' in e.message else 0))


class QClearCommand(BaseCommandHandler):
    """/qclear — clear the queue."""

    command = 'qclear'
    description = 'پاک کردن صف'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        count = await manager.clear_queue(message.chat.id)
        await message.reply(Messages.QUEUE_CLEARED.format(count=count))


class QJumpCommand(BaseCommandHandler):
    """/qjump <position> — jump to a specific track."""

    command = 'qjump'
    description = 'پرش به آهنگ مشخص'
    admin_only = True

    async def handle(self, client: Client, message: Message, user: User) -> None:
        from bot.services.queue.registry import get_queue_manager
        manager = get_queue_manager()

        if manager is None or not manager._started:
            await message.reply(Messages.QUEUE_NOT_STARTED)
            return

        if not message.command or len(message.command) < 2:
            await message.reply('❌ استفاده: `/qjump <موقعیت>`\nمثال: `/qjump 3`')
            return

        try:
            position = int(message.command[1])
        except ValueError:
            await message.reply('❌ لطفاً یک عدد معتبر وارد کنید.')
            return

        try:
            entry = await manager.jump_to(message.chat.id, position)
            if entry:
                await message.reply(Messages.QUEUE_JUMPED.format(position=position, title=entry.display_title))
        except InvalidPositionError as e:
            await message.reply(Messages.QUEUE_INVALID_POSITION.format(max=e.message.split('')[-1] if 'تا' in e.message else 0))
        except QueueEmptyError:
            await message.reply(Messages.QUEUE_EMPTY)


# ========================================
# Registration
# ========================================

def register(app: Client) -> None:
    """Register all queue command handlers."""
    handlers = [
        QAddCommand(),
        QPlayCommand(),
        QPauseCommand(),
        QResumeCommand(),
        QSkipCommand(),
        QPrevCommand(),
        QStopCommand(),
        QQueueCommand(),
        QStatusCommand(),
        QLoopCommand(),
        QShuffleCommand(),
        QVolumeCommand(),
        QMuteCommand(),
        QRemoveCommand(),
        QClearCommand(),
        QJumpCommand(),
    ]

    for handler in handlers:
        @app.on_message(filters.command(handler.command))
        async def _wrapper(
            client: Client,
            message: Message,
            _h: BaseCommandHandler = handler,
        ) -> None:
            await _h.execute(client, message)

        logger.debug('Registered queue command', command=handler.command)
